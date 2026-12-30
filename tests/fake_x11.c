/* X11 test double. Simulate resource remapping, cursor notifications,
 * and applications loading a new named cursor while a button is held. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <signal.h>
typedef unsigned long XID;
typedef XID Atom;
typedef struct _XDisplay {int dummy;} Display;
typedef struct {
    int type; unsigned long serial; int send_event; Display *display;
    XID window; int subtype; unsigned long cursor_serial,timestamp; Atom cursor_name;
} CursorEvent;
typedef union {int type; long pad[24]; CursorEvent cursor;} Event;
static Display display;
static struct {int used,image;char name[96];} slots[256];
static char atoms[32][96];static int atom_count=1;
static int next=1,step=0,subscribed=0,current=0,queued=0,replacements=0;
static int visible[3]={2,2,9};
static char names[3][96]={"left_ptr","default","xterm"};
static Atom queued_name;
static const unsigned masks[]={256,0,256,256,256,256,0,256,0,256};
static const int expected[][2]={{0,0},{0,0},{0,0},{1,1},{1,1},{1,1},{1,1},{0,0},{1,1},{0,0}};
Atom XInternAtom(Display *d,const char *name,int only){
    (void)d;(void)only;for(int i=1;i<atom_count;++i)if(!strcmp(name,atoms[i]))return i;
    if(atom_count>=32)abort();
    snprintf(atoms[atom_count],96,"%s",name);return atom_count++;
}
static void notify(void){
    if(subscribed){queued=1;queued_name=XInternAtom(&display,names[current],0);}
}
void XFixesSelectCursorInput(Display *d,XID w,unsigned long mask){(void)d;(void)w;if(mask!=1)abort();subscribed=1;}
int XPending(Display *d){(void)d;return queued;}
int XNextEvent(Display *d,Event *e){(void)d;memset(e,0,sizeof *e);e->cursor.type=41;e->cursor.cursor_name=queued_name;queued=0;return 0;}
Display *XOpenDisplay(const char *s){(void)s;return &display;}
int XCloseDisplay(Display *d){
    (void)d;if(visible[0]!=0||visible[1]!=0||visible[2]!=9||
    strcmp(names[0],"left_ptr")||strcmp(names[1],getenv("POINTDROP_TEST_GROUPED")?"left_ptr":"default"))abort();
    return 0;
}
XID XDefaultRootWindow(Display *d){(void)d;return 1;}
int XFixesQueryExtension(Display *d,int *e,int *r){(void)d;*e=40;*r=0;return 1;}
int XFixesQueryVersion(Display *d,int *a,int *b){(void)d;(void)a;(void)b;return 1;}
int XSync(Display *d,int v){(void)d;(void)v;return 0;}
XID XcursorFilenameLoadCursor(Display *d,const char *path){
    (void)d;if(next>=256)abort();
    slots[next].used=1;slots[next].image=!strcmp(path,"active");return next++;
}
void XcursorSetTheme(Display *d,const char *name){
    (void)d;if(strcmp(name,"Mint-Y"))abort();
    visible[0]=1;visible[1]=1;strcpy(names[0],"pointdrop-held-left_ptr");strcpy(names[1],"pointdrop-idle-default");
}
int XcursorSetDefaultSize(Display *d,int size){(void)d;if(size!=24)abort();return 1;}
XID XcursorLibraryLoadCursor(Display *d,const char *name){
    if(strcmp(name,"left_ptr") && strcmp(name,"default"))return 0;
    return XcursorFilenameLoadCursor(d,"idle");
}
int XFreeCursor(Display *d,XID id){(void)d;slots[id].used=0;return 0;}
void XFixesSetCursorName(Display *d,XID id,const char *name){
    (void)d;snprintf(slots[id].name,sizeof slots[id].name,"%s",name);
}
void XFixesChangeCursorByName(Display *d,XID id,const char *name){
    (void)d;int image=slots[id].image;
    char new_name[96];snprintf(new_name,sizeof new_name,"%s",slots[id].name);
    for(int j=0;j<3;++j)if(!strcmp(names[j],name)){
        visible[j]=image;snprintf(names[j],sizeof names[j],"%s",new_name);
        if(j==current)notify();
        replacements++;
    }
    for(int i=1;i<next;++i)
        if(slots[i].used&&!strcmp(slots[i].name,name)){
            slots[i].image=image;snprintf(slots[i].name,sizeof slots[i].name,"%s",new_name);
        }
}
int XQueryPointer(Display *d,XID root,XID *r,XID *c,int *rx,int *ry,int *wx,int *wy,unsigned *mask){
    (void)d;(void)root;(void)r;(void)c;(void)rx;(void)ry;(void)wx;(void)wy;
    if(step==10){
        if(visible[0]!=1||visible[1]!=1||visible[2]!=9)abort();
        raise(SIGTERM);return 0;
    }
    if(visible[0]!=expected[step][0]||visible[1]!=expected[step][1]||visible[2]!=9){
        fprintf(stderr,"State mismatch at step %d: %d %d %d\n",step,visible[0],visible[1],visible[2]);abort();
    }
    /* A browser installs a new idle pointer while still held. */
    if(step==3){current=1;visible[1]=0;strcpy(names[1],"default");notify();}
    /* Switching to an unselected text role must not change its image. */
    if(step==4){current=2;notify();}
    if(step==5){current=0;notify();}
    /* Prevent an infinite notification/replacement feedback loop. */
    if(replacements>90)abort();
    *mask=masks[step++];return 1;
}
