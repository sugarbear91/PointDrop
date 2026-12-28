/* Test double for named-cursor replacement: every matching resource ID
 * is remapped, as can happen with server-side replacement. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <signal.h>
typedef unsigned long XID;
typedef struct _XDisplay {int dummy;} Display;
static Display display;
static struct {int used, image; char name[64];} slots[128];
static int next=1,step=0,visible[2]={2,2};
static const unsigned masks[]={256,0,256,256,0,256,0,256};
static const int expected[]={0,0,0,1,1,0,1,0};
Display *XOpenDisplay(const char *s){(void)s;return &display;}
int XCloseDisplay(Display *d){(void)d;if(visible[0]!=0||visible[1]!=0)abort();return 0;}
XID XDefaultRootWindow(Display *d){(void)d;return 1;}
int XFixesQueryExtension(Display *d,int *e,int *r){(void)d;(void)e;(void)r;return 1;}
int XFixesQueryVersion(Display *d,int *a,int *b){(void)d;(void)a;(void)b;return 1;}
int XSync(Display *d,int v){(void)d;(void)v;return 0;}
XID XcursorFilenameLoadCursor(Display *d,const char *path){
    (void)d;if(next>=128)abort();
    slots[next].used=1;slots[next].image=!strcmp(path,"active");return next++;
}
int XFreeCursor(Display *d,XID id){(void)d;slots[id].used=0;return 0;}
void XFixesSetCursorName(Display *d,XID id,const char *name){
    (void)d;snprintf(slots[id].name,sizeof slots[id].name,"%s",name);
}
void XFixesChangeCursorByName(Display *d,XID id,const char *name){
    (void)d;int image=slots[id].image;
    int alias=!strcmp(name,"default");
    visible[alias]=image;
    for(int i=1;i<next;++i)
        if(slots[i].used&&!strcmp(slots[i].name,name))slots[i].image=image;
}
int XQueryPointer(Display *d,XID root,XID *r,XID *c,int *rx,int *ry,int *wx,int *wy,unsigned *mask){
    (void)d;(void)root;(void)r;(void)c;(void)rx;(void)ry;(void)wx;(void)wy;
    if(step==8){
        if(visible[0]!=1||visible[1]!=1)abort();
        raise(SIGTERM);return 0;
    }
    if(visible[0]!=expected[step]||visible[1]!=expected[step]){
        fprintf(stderr,"State mismatch at step %d: %d %d expected %d\n",step,visible[0],visible[1],expected[step]);abort();
    }
    *mask=masks[step++];return 1;
}
