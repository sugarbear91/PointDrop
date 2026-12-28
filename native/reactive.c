/* Point Drop X11 reactive pointer helper.
 * Reads only the pointer button mask; never grabs or synthesizes input.
 * Xlib ABI types/prototypes are declared here to avoid requiring headers
 * on a Linux Mint installation with runtime libraries already installed.
 */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <signal.h>
#include <time.h>
#include <errno.h>
typedef struct _XDisplay Display;
typedef unsigned long XID;
typedef XID Window;
typedef XID Cursor;
extern Display *XOpenDisplay(const char *);
extern int XCloseDisplay(Display *);
extern Window XDefaultRootWindow(Display *);
extern int XQueryPointer(Display *,Window,Window *,Window *,int *,int *,int *,int *,unsigned int *);
extern int XSync(Display *,int);
extern int XFreeCursor(Display *,Cursor);
extern int XFixesQueryExtension(Display *,int *,int *);
extern int XFixesQueryVersion(Display *,int *,int *);
extern void XFixesSetCursorName(Display *,Cursor,const char *);
extern void XFixesChangeCursorByName(Display *,Cursor,const char *);
extern Cursor XcursorFilenameLoadCursor(Display *,const char *);
#define MAX_ALIASES 12
#define LEFT_BUTTON_MASK (1u<<8)
static volatile sig_atomic_t running=1;
static void stop(int sig){(void)sig;running=0;}
static int state(unsigned mask){return (mask & LEFT_BUTTON_MASK)!=0;}
static int probe(Display *d){
    int event,error,major=2,minor=0;
    return d && XFixesQueryExtension(d,&event,&error) && XFixesQueryVersion(d,&major,&minor) && major>=2;
}
/* XFixes may rewrite existing cursor resource IDs. Never reuse a
 * replacement ID on the next transition; load an independent source. */
static int apply_state(Display *d,const char *path,int n,char **aliases){
    Cursor fresh[MAX_ALIASES]={0};
    for(int i=0;i<n;++i){
        fresh[i]=XcursorFilenameLoadCursor(d,path);
        if(!fresh[i]){
            for(int j=0;j<i;++j)XFreeCursor(d,fresh[j]);
            fprintf(stderr,"Could not load native cursor file.\n");
            return 0;
        }
    }
    for(int i=0;i<n;++i){
        XFixesSetCursorName(d,fresh[i],aliases[i]);
        XFixesChangeCursorByName(d,fresh[i],aliases[i]);
    }
    XSync(d,0);
    for(int i=0;i<n;++i)XFreeCursor(d,fresh[i]);
    XSync(d,0);
    return 1;
}
int main(int argc,char **argv){
    if(argc==2 && !strcmp(argv[1],"--self-test")){
        return state(0)==0 && state(LEFT_BUTTON_MASK)==1 && state(1u<<10)==0 ? 0:1;
    }
    Display *d=XOpenDisplay(NULL);
    if(!probe(d)){fprintf(stderr,"An X11 display with XFixes 2+ is required.\n");if(d)XCloseDisplay(d);return 2;}
    if(argc==2 && !strcmp(argv[1],"--probe")){XCloseDisplay(d);return 0;}
    if(argc<5 || argc-4>MAX_ALIASES || strcmp(argv[1],"--run")){
        fprintf(stderr,"Usage: pointdrop-reactive --run idle.xcur active.xcur alias ...\n");XCloseDisplay(d);return 2;
    }
    int n=argc-4;
    Cursor check=XcursorFilenameLoadCursor(d,argv[3]);
    if(!check){fprintf(stderr,"Could not load pressed cursor.\n");XCloseDisplay(d);return 3;}
    XFreeCursor(d,check);
    struct sigaction sa={0};sa.sa_handler=stop;sigemptyset(&sa.sa_mask);
    sigaction(SIGTERM,&sa,NULL);sigaction(SIGINT,&sa,NULL);sigaction(SIGHUP,&sa,NULL);
    Window root=XDefaultRootWindow(d),root_return,child;
    int rx,ry,wx,wy,last=0,armed=0,failed=0;
    unsigned int mask;
    if(!apply_state(d,argv[2],n,argv+4)){XCloseDisplay(d);return 3;}
    puts("READY");fflush(stdout);
    const struct timespec interval={.tv_sec=0,.tv_nsec=20000000L};
    while(running){
        if(XQueryPointer(d,root,&root_return,&child,&rx,&ry,&wx,&wy,&mask)){
            int pressed=state(mask);
            /* Ignore an already-held activation click until released. */
            if(!armed){if(!pressed)armed=1;}
            else if(pressed!=last){
                if(!apply_state(d,pressed?argv[3]:argv[2],n,argv+4)){failed=1;break;}
                last=pressed;
            }
        }
        nanosleep(&interval,NULL);
    }
    /* Restore idle on every graceful exit, even if the click was held. */
    if(!apply_state(d,argv[2],n,argv+4))failed=1;
    XCloseDisplay(d);
    return failed?3:0;
}
