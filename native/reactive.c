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
typedef XID Atom;
/* Xlib's XEvent union is 24 longs; the cursor notification's prefix
 * matches XFixesCursorNotifyEvent in the public XFixes ABI. */
typedef struct {
    int type; unsigned long serial; int send_event; Display *display;
    Window window; int subtype; unsigned long cursor_serial;
    unsigned long timestamp; Atom cursor_name;
} CursorEvent;
typedef union {int type; long pad[24]; CursorEvent cursor;} Event;
extern int XPending(Display *);
extern int XNextEvent(Display *,Event *);
extern Atom XInternAtom(Display *,const char *,int);
extern void XFixesSelectCursorInput(Display *,Window,unsigned long);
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
extern Cursor XcursorLibraryLoadCursor(Display *,const char *);
extern void XcursorSetTheme(Display *,const char *);
extern int XcursorSetDefaultSize(Display *,int);
#define MAX_ALIASES 32
#define CURSOR_NOTIFY 1
#define DISPLAY_CURSOR_NOTIFY_MASK 1UL
#define LEFT_BUTTON_MASK (1u<<8)
static volatile sig_atomic_t running=1;
static void stop(int sig){(void)sig;running=0;}
static int state(unsigned mask){return (mask & LEFT_BUTTON_MASK)!=0;}
static int probe(Display *d,int *event){
    int error,major=2,minor=0;
    return d && XFixesQueryExtension(d,event,&error) && XFixesQueryVersion(d,&major,&minor) && major>=2;
}
/* Mark our own idle/held images so notification-triggered repairs
 * cannot continuously reapply the cursor and restart animation. */
typedef struct {
    const char *alias;
    char idle[96],held[96];
    Atom original_atom,idle_atom,held_atom;
} Alias;
static int apply_state(Display *d,const char *path,int n,Alias *aliases,int state){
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
        Alias *a=&aliases[i];
        XFixesSetCursorName(d,fresh[i],state<0?a->alias:state?a->held:a->idle);
        XFixesChangeCursorByName(d,fresh[i],a->alias);
        XFixesChangeCursorByName(d,fresh[i],a->idle);
        XFixesChangeCursorByName(d,fresh[i],a->held);
    }
    XSync(d,0);
    for(int i=0;i<n;++i)XFreeCursor(d,fresh[i]);
    XSync(d,0);
    return 1;
}
/* Latest visible cursor change only. Ignore unrelated/unnamed cursors.
 * Native Xcursor animations keep their own timing. */
static int repair_index(Display *d,int event_base,Alias *aliases,int n,int state){
    Atom name=0;int seen=0;
    for(int count=0;count<256 && XPending(d)>0;++count){
        Event ev;XNextEvent(d,&ev);
        if(ev.type==event_base+CURSOR_NOTIFY){
            name=ev.cursor.cursor_name;seen=1;
        }
    }
    if(!seen || !name)return -1;
    for(int i=0;i<n;++i){
        Alias *a=&aliases[i];
        if(name==a->original_atom || name==(state?a->idle_atom:a->held_atom))return i;
    }
    return -1;
}
/* Restore named resources already held by X11 clients, without starting
 * another background process or changing the user's XSettings. */
static int refresh_theme(Display *d,int argc,char **argv){
    if(argc<6 || (argc-4)%2 || argc>260)return 2;
    XcursorSetTheme(d,argv[2]);
    int size=atoi(argv[3]);
    if(size>=8 && size<=256)XcursorSetDefaultSize(d,size);
    int replaced=0,skipped=0;
    for(int i=4;i<argc;i+=2){
        const char *alias=argv[i],*canonical=argv[i+1];
        if(strlen(alias)>64 || strlen(canonical)>64)return 2;
        Cursor fresh=XcursorLibraryLoadCursor(d,alias);
        if(!fresh && strcmp(alias,canonical))fresh=XcursorLibraryLoadCursor(d,canonical);
        if(!fresh){++skipped;continue;}
        char idle[96],held[96];
        snprintf(idle,sizeof idle,"pointdrop-idle-%s",alias);
        snprintf(held,sizeof held,"pointdrop-held-%s",alias);
        XFixesSetCursorName(d,fresh,alias);
        XFixesChangeCursorByName(d,fresh,alias);
        XFixesChangeCursorByName(d,fresh,idle);
        XFixesChangeCursorByName(d,fresh,held);
        XFreeCursor(d,fresh);++replaced;
    }
    XSync(d,0);
    if(!replaced || skipped){
        fprintf(stderr,"Refreshed %d cursor names; %d were unavailable in this theme. Reopen affected applications.\n",replaced,skipped);
        return 3;
    }
    return 0;
}
int main(int argc,char **argv){
    if(argc==2 && !strcmp(argv[1],"--self-test")){
        return state(0)==0 && state(LEFT_BUTTON_MASK)==1 && state(1u<<10)==0 ? 0:1;
    }
    Display *d=XOpenDisplay(NULL);
    int event_base=0;
    if(!probe(d,&event_base)){fprintf(stderr,"An X11 display with XFixes 2+ is required.\n");if(d)XCloseDisplay(d);return 2;}
    if(argc==2 && !strcmp(argv[1],"--probe")){XCloseDisplay(d);return 0;}
    if(argc>=2 && !strcmp(argv[1],"--refresh-theme")){int result=refresh_theme(d,argc,argv);XCloseDisplay(d);return result;}
    if(argc<5 || argc-4>MAX_ALIASES || strcmp(argv[1],"--run")){
        fprintf(stderr,"Usage: pointdrop-reactive --run idle.xcur active.xcur alias ...\n");XCloseDisplay(d);return 2;
    }
    int n=argc-4;
    Alias aliases[MAX_ALIASES]={0};
    for(int i=0;i<n;++i){
        Alias *a=&aliases[i];a->alias=argv[i+4];
        if(strlen(a->alias)>64){XCloseDisplay(d);return 2;}
        snprintf(a->idle,sizeof a->idle,"pointdrop-idle-%s",a->alias);
        snprintf(a->held,sizeof a->held,"pointdrop-held-%s",a->alias);
        a->original_atom=XInternAtom(d,a->alias,0);
        a->idle_atom=XInternAtom(d,a->idle,0);
        a->held_atom=XInternAtom(d,a->held,0);
    }
    Cursor check=XcursorFilenameLoadCursor(d,argv[3]);
    if(!check){fprintf(stderr,"Could not load pressed cursor.\n");XCloseDisplay(d);return 3;}
    XFreeCursor(d,check);
    struct sigaction sa={0};sa.sa_handler=stop;sigemptyset(&sa.sa_mask);
    sigaction(SIGTERM,&sa,NULL);sigaction(SIGINT,&sa,NULL);sigaction(SIGHUP,&sa,NULL);
    Window root=XDefaultRootWindow(d),root_return,child;
    int rx,ry,wx,wy,last=0,armed=0,failed=0;
    unsigned int mask;
    if(!apply_state(d,argv[2],n,aliases,0)){XCloseDisplay(d);return 3;}
    XFixesSelectCursorInput(d,root,DISPLAY_CURSOR_NOTIFY_MASK);
    XSync(d,0);
    puts("READY");fflush(stdout);
    const struct timespec interval={.tv_sec=0,.tv_nsec=20000000L};
    while(running){
        if(XQueryPointer(d,root,&root_return,&child,&rx,&ry,&wx,&wy,&mask)){
            int pressed=state(mask);
            /* Ignore an already-held activation click until released. */
            if(!armed){if(!pressed)armed=1;}
            else if(pressed!=last){
                if(!apply_state(d,pressed?argv[3]:argv[2],n,aliases,pressed)){failed=1;break;}
                last=pressed;
            }
        }
        /* Repair a newly loaded selected cursor even without a button change. */
        int idx=repair_index(d,event_base,aliases,n,last);
        if(idx>=0 && !apply_state(d,last?argv[3]:argv[2],1,&aliases[idx],last)){
            failed=1;break;
        }
        nanosleep(&interval,NULL);
    }
    /* Restore idle on every graceful exit, even if the click was held. */
    if(!apply_state(d,argv[2],n,aliases,-1))failed=1;
    XCloseDisplay(d);
    return failed?3:0;
}
