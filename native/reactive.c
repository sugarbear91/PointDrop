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
    Cursor idle[MAX_ALIASES]={0}, active[MAX_ALIASES]={0};
    for(int i=0;i<n;++i){
        idle[i]=XcursorFilenameLoadCursor(d,argv[2]);
        active[i]=XcursorFilenameLoadCursor(d,argv[3]);
        if(!idle[i] || !active[i]){fprintf(stderr,"Could not load native cursor files.\n");XCloseDisplay(d);return 3;}
        XFixesSetCursorName(d,idle[i],argv[i+4]);XFixesSetCursorName(d,active[i],argv[i+4]);
    }
    struct sigaction sa={0};sa.sa_handler=stop;sigemptyset(&sa.sa_mask);
    sigaction(SIGTERM,&sa,NULL);sigaction(SIGINT,&sa,NULL);sigaction(SIGHUP,&sa,NULL);
    Window root=XDefaultRootWindow(d),root_return,child;
    int rx,ry,wx,wy,last=0;
    unsigned int mask;
    XSync(d,0);
    puts("READY");fflush(stdout);
    const struct timespec interval={.tv_sec=0,.tv_nsec=20000000L};
    while(running){
        if(XQueryPointer(d,root,&root_return,&child,&rx,&ry,&wx,&wy,&mask)){
            int pressed=state(mask);
            if(pressed!=last){
                for(int i=0;i<n;++i)
                    XFixesChangeCursorByName(d,pressed?active[i]:idle[i],argv[i+4]);
                XSync(d,0);last=pressed;
            }
        }
        nanosleep(&interval,NULL);
    }
    /* Restore the selected static idle cursor before exiting. */
    if(last){
        for(int i=0;i<n;++i)XFixesChangeCursorByName(d,idle[i],argv[i+4]);
        XSync(d,0);
    }
    for(int i=0;i<n;++i){XFreeCursor(d,idle[i]);XFreeCursor(d,active[i]);}
    XCloseDisplay(d);
    return 0;
}
