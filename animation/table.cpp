// An original CPU ray-traced short. Units are ball radii. +Y up, +Z down the table.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#endif

using F = float;
struct V {
    F x, y, z;
    V operator+(V b) const { return {x+b.x,y+b.y,z+b.z}; }
    V operator-(V b) const { return {x-b.x,y-b.y,z-b.z}; }
    V operator*(F b) const { return {x*b,y*b,z*b}; }
    V operator*(V b) const { return {x*b.x,y*b.y,z*b.z}; }
};
F dot(V a,V b){ return a.x*b.x+a.y*b.y+a.z*b.z; }
V cross(V a,V b){ return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x}; }
V unit(V a){return a*(1/sqrtf(dot(a,a)));}
F sq(F x){return x*x;}
F clamp(F x){return fminf(1,fmaxf(0,x));}
F ramp(F x,F a,F b){x=clamp((x-a)/(b-a));return x*x*(3-2*x);}
V mix(V a,V b,F k){return a+(b-a)*k;}
V yaw(V p,F a){return {cosf(a)*p.x+sinf(a)*p.z,p.y,cosf(a)*p.z-sinf(a)*p.x};}
V pitch(V p,F a){return {p.x,cosf(a)*p.y-sinf(a)*p.z,sinf(a)*p.y+cosf(a)*p.z};}
unsigned seed=34252;
F rnd(){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;return (seed>>8)*(1.f/16777216);}
F grain(int x,int y){
    unsigned v=(unsigned)x*1597334677u ^ (unsigned)y*3812015801u;
    v=(v^(v>>16))*0x7feb352du; v=(v^(v>>15))*0x846ca68bu;
    return (v^(v>>16))*(1.f/4294967296.f);
}
F noise(F x,F y){
    int i=floorf(x),j=floorf(y);
    F u=ramp(x-i,0,1),v=ramp(y-j,0,1);
    return (1-v)*((1-u)*grain(i,j)+u*grain(i+1,j))+v*((1-u)*grain(i,j+1)+u*grain(i+1,j+1));
}

constexpr V white{1,1,1}, black{.008f,.004f,.014f}, up{0,1,0};
constexpr F pocket=20, edge=18.32f;
struct Ball { V pos, color; F radius; };
Ball balls[12];
int count;
V eye, aim, forward, right, vertical;
F timeS, field, focus, aperture, turn, spin, look, blink, panic, speech, tilt;
bool real;
F pulse(F at,F width){return ramp(fabsf(timeS-at),width,0);}
void scene(F t){
    timeS=t; real=t>=8;
    F elapsed=fmaxf(0,t-4);
    F distance=4.6f*elapsed-.18f*sq(elapsed);
    F fall=fmaxf(0,t-9.015f);
    F z=fminf(distance,20.44f);
    F hop=0;
    for(int k=0;k<3;k++){
        F q=(t-4-k*.49f)/.49f;
        hop+=fmaxf(0,4*q*(1-q))*(.84f-.32f*k);
    }
    V hero{0,1+hop-11.2f*sq(fall),z};
    V cue{0,1,-7+5*clamp((t-3.5f)*2)-.35f*elapsed};
    count=0;
    balls[count++]={hero,{.015f,.018f,.052f},1};
    balls[count++]={cue,{.96f,.86f,.69f},1};
    balls[count++]={{-3.8f,1,6},{.95f,.057f,.014f},1};
    balls[count++]={{3.2f,1,9},{1,.44f,.01f},1};
    balls[count++]={{-2.6f,1,12},{.065f,.14f,.82f},1};
    balls[count++]={{-5.7f,1,-10},{.95f,.13f,.04f},1};
    balls[count++]={{-3,1,-6},{.045f,.47f,.18f},1};
    balls[count++]={{4.6f,1,15},{.85f,.28f,.008f},1};
    // Animate eye lines before head turns, then spin through two full revolutions.
    panic=ramp(t,.36f,.51f)-ramp(t,1.35f,1.85f)+ramp(t,3.8f,4.05f);
    look=.10f*sinf(t*5)+.78f*pulse(.54f,.38f)-.8f*pulse(1.37f,.31f);
    blink=1-.96f*(pulse(.30f,.073f)+pulse(1.15f,.08f)+pulse(2.56f,.085f)+pulse(3.98f,.12f)+pulse(5.76f,.09f));
    speech=pulse(.57f,.15f)+pulse(.81f,.15f)+pulse(1.22f,.19f)+pulse(1.58f,.18f)
          +pulse(2.22f,.18f)+pulse(2.56f,.1f)+pulse(2.93f,.25f)+pulse(5.65f,.26f)+pulse(6.10f,.26f);
    turn=-.23f+.82f*ramp(t,.40f,.69f)-.54f*ramp(t,1.02f,1.34f)+.22f*sinf(t*5);
    tilt=.09f*sinf(t*6)+.06f*speech;
    spin=6.283185f*(ramp(t,4.03f,5.22f)+ramp(t,6.34f,7.77f));
    if(t<2){
        F zoom=ramp(t,.15f,.68f);
        eye={1.22f-.88f*t,1.55f+.3f*sinf(t*2),5.7f-1.6f*zoom+.55f*ramp(t,1.2f,1.9f)};
        aim={0,1,0};field=.60f;
    }else if(t<3.5f){
        eye=cue+V{2.8f-1.45f*(t-2),1.2f,4.2f};
        aim=cue;field=.65f;turn=.5f;look=-.18f;
    }else if(t<4.2f){
        eye={9,3,-2.5f};
        aim={0,1,-2.55f+2.9f*(t-3.5f)};field=.94f;turn=1.38f;
    }else if(t<6.45f){
        eye=V{1.85f*cosf((t-4.2f)*1.8f),1.42f+.18f*sinf(t*10),z+5.25f};
        aim={0,1+hop*.78f,z};field=.62f-.10f*ramp(t,5.3f,5.61f);turn=.22f*sinf(t*7)-.19f;
    }else if(!real){
        eye=V{-1.85f+1.35f*(t-6.45f),6.2f-2.65f*(t-6.45f),z+5.32f};
        aim=hero;field=.79f-.21f*ramp(t,6.45f,8);
    }else{
        F k=ramp(t,8,10);
        eye={-2.15f+1.55f*k,5.7f+.46f*k,24.5f-.9f*k};
        aim={0,.42f,16.3f+3.45f*ramp(t,8,9.56f)};field=.56f;
    }
    forward=unit(aim-eye);right=unit(cross(forward,up));vertical=cross(right,forward);
    focus=dot((t>=2&&t<3.5f?cue:hero)-eye,forward);
    if(real)focus=dot(V{0,fmaxf(0,hero.y),fminf(z,19.65f)}-eye,forward);
    aperture=real?.074f:.036f;
}

// Overhead softboxes, pendant shades, backlit bar windows and reflected bulbs.
V room(V o,V d,bool reflection){
    V c=real?V{.018f,.013f,.009f}:V{.044f,.017f,.094f};
    if(d.y>0){
        F x=o.x+d.x*(9-o.y)/d.y, z=o.z+d.z*(9-o.y)/d.y;
        F stripe=fabsf(remainderf(z,6.5f));
        if(fabsf(x)<3.15f && stripe<.68f && fabsf(z)<24)return V{1,.86f,.63f}*(reflection?2.45f:6);
        if(fabsf(fabsf(x)-4.5f)<.22f && stripe<2.1f && fabsf(z)<24)return V{.62f,.9f,1}*2;
    }
    F u=atan2f(d.x,d.z)*11,v=d.y*13+1.08f;
    int i=floorf(u),j=floorf(v);
    F x=u-floorf(u)-.5f,y=v-floorf(v)-.5f;
    F r=grain(i,j),b=sq(x)+sq(y);
    V warm{1,.39f,.08f},cool{.1f,.7f,1};
    V tint=r>.53f?warm:cool;
    if(v>0&&v<5){
        c=c+tint*(.027f+r*.096f);
        if(fabsf(x)<.41f&&fabsf(y)<.4f&&r>.91f)c=c+tint*1.35f;
        if(r>.7f)c=c+tint*(.015f/(.003f+b));
        if(b<.014f&&r>.7f)c=c+tint*6;
    }
    if(v>1.3f && v<1.46f)c=c+(real?warm:cool)*1.32f;
    if(v>3.9f && v<4.04f)c=c+warm*1.6f;
    if(real && reflection && d.y>.27f && fabsf(d.x-.69f)<.21f && fabsf(d.z-.46f)<.12f)
        c=c+V{1,.96f,.85f}*2.35f;
    if(!real)c=c+V{.07f,.04f,.16f}*(1-clamp(fabsf(v-2)*.34f));
    return c;
}

F hole(V p){return sq(p.x)+sq((p.z-pocket));}
V cloth(V p){
    F shadow=1;
    for(int k=0;k<count;k++){
        V q=p-balls[k].pos;
        F r2=sq(q.x)+sq(q.z);
        shadow*=1-.76f/(1+5*r2)/fmaxf(1,balls[k].pos.y);
        shadow*=1-.51f/(1+sq(q.x-.26f)+sq(q.z+.27f));
    }
    F h=hole(p);
    shadow*=.38f+.62f*ramp(h,2.77f,4.7f);
    F light=1/(1+.029f*sq(p.x));
    if(!real)return V{.021f,.47f,.51f}*(light*shadow*(.7f+.14f*cosf(p.z*1.2f)));
    F nap=.68f+.48f*grain(floorf(p.x*304),floorf(p.z*333))+.16f*noise(p.x*64,p.z*64)
         +.09f*noise(p.x*6,p.z*6)+.065f*sinf(p.x*354+p.z*596);
    return V{.016f,.255f,.148f}*(nap*light*shadow*(.86f+.12f*sinf(p.z)));
}

// Painted number inlays use spherical coordinates on the rolling rigid body.
V eight(V n,V col,bool cartoon){
    V q=cartoon?pitch(n,.78f):pitch(n,-(timeS-8)*2.81f+.92f);
    if(!cartoon && q.z<0)q=q*(-1);
    F scale=cartoon?.235f:.442f;
    F x=q.x/scale,y=q.y/scale;
    if(q.z<=0 || x*x+y*y>1)return col;
    F lobe=sq(x)+sq(fabsf(y)-.266f);
    bool ink=lobe<.111f&&lobe>.029f;
    return ink?black:V{1,.943f,.78f};
}
V face(V n,V albedo,bool cue,F &gloss){
    V q=pitch(yaw(n,-turn),-tilt-spin);
    if(!cue)albedo=eight(q,albedo,true);
    if(q.z<.24f)return albedo;
    F x=q.x, y=q.y;
    F s=x<0?-1:1;
    F a=fabsf(x)-.306f,b=y-.067f;
    F openness=blink*(cue?.72f:1+.16f*panic);
    F er=sq(a/.235f)+sq(b/(.268f*openness));
    // White sclera, iris, pupil, and two specular glints on each eye.
    if(er<1.14f){
        gloss=.12f;
        if(er>1)return black;
        F u=a*s-look*.114f+s*.033f,v=b+.021f-.03f*sinf(4*timeS);
        F ir=sq(u)+sq(v);
        if(ir>sq(.147f-.024f*panic))return white*(1.15f-.23f*er);
        if(sq(u+.041f)+sq(v-.058f)<.00142f||sq(u-.046f)+sq(v+.04f)<.00033f)return white*3;
        return ir<sq(.1f-.024f*panic)?black:V{.26f,.11f,.028f}*(1-4*v);
    }
    F brow=b-.344f-.067f*panic+(cue?-.36f:.38f)*a+.84f*sq(a);
    if(fabsf(a)<.207f && fabsf(brow)<.044f*(1-12*sq(a))){
        gloss=.14f;return cue?black:V{1,.65f,.17f};
    }
    F cheek=sq((fabsf(x)-.548f)/.134f)+sq((y+.195f)/.061f);
    if(cheek<1)albedo=mix(albedo,V{1,.22f,.12f},.63f*(1-cheek));
    F w=.196f+.056f*speech+.035f*cue;
    F h=.047f+.066f*panic+.104f*speech;
    F dy=y+.335f+(cue?-1.35f:1.04f)*sq(x);
    F m=sq(x/w)+sq(dy/h);
    if(m<1.24f){
        gloss=.06f;
        if(m>1)return cue?black:V{.49f,.20f,.117f};
        if(dy/h>.53f)return white*1.4f;
        if(dy/h<-.42f+sq(x/w)*.32f)return V{1,.126f,.13f};
        return V{.08f,.003f,.025f};
    }
    return albedo;
}

// The end rail is interrupted by the round leather-lined side pocket.
V rail(V p){
    F h=hole(p);
    if(h<4.64f) {
        F grainy=noise(p.x*172,p.z*172);
        F highlight=.34f*ramp(fabsf(h-3.1f),.37f,0);
        F stitching=fabsf(h-4.1f)<.027f && sinf(atan2f(p.x,p.z-pocket)*74)>0?.28f:0;
        return V{.068f,.034f,.018f}*(.4f+grainy)+V{1,.79f,.54f}*(highlight+stitching);
    }
    if(p.z<20.95f)return cloth(p)*.79f;
    F n=noise(p.x*1.6f,p.z*16)+.37f*noise(p.x*2,p.z*127);
    F l=.085f+.09f*sinf(9*n+p.z*39)+.15f*n;
    return V{1,.315f,.106f}*l+V{.17f,.12f,.09f}*ramp(fabsf(p.z-21.22f),.117f,.0f);
}

V trace(V o,V d,int depth=0){
    F t=1e5f;
    int id=-1;
    for(int k=0;k<count;k++){
        V q=balls[k].pos-o;
        F b=dot(q,d);
        F disc=b*b+1-dot(q,q);
        if(disc>0&&b>0){
            F a=b-sqrtf(disc);
            if(a>.001f&&a<t){id=k;t=a;}
        }
    }
    if(d.y<-.00001f){
        F dist=-o.y/d.y;
        V p=o+d*dist;
        if(dist>0 && dist<t && fabsf(p.x)<9 && p.z>-17 && p.z<=20 && hole(p)>sq(1.68f)){
            t=dist;id=-2;
        }
        // Near rail top, then the dark wall inside the pocket.
        dist=(1.15f-o.y)/d.y;
        p=o+d*dist;
        if(dist>0 && dist<t && p.z>=20 && p.z<23.5f && fabsf(p.x)<9 && hole(p)>sq(1.68f)){
            t=dist;id=-3;
        }
        if(real){
            if(d.z<0 && o.z>20 && p.z<20){
                F a=(20-o.z)/d.z;
                V q=o+d*a;
                if(q.y>=0&&q.y<1.15f&&fabsf(q.x)>1.68f&&a<t){id=-3;t=a;}
            }
            F aa=sq(d.x)+sq(d.z),b=o.x*d.x+(o.z-20)*d.z;
            F disc=b*b-aa*(hole(o)-sq(1.68f));
            if(disc>0){
                F a=(-b+sqrtf(disc))/aa;
                V q=o+d*a;
                if(a>0 && a<t && q.y<(q.z>=20?1.15f:0))return V{.029f,.017f,.012f}*clamp(1+.59f*q.y);
            }
        }
    }
    V p=o+d*t;
    if(id==-1)return room(o,d,depth>0);
    if(id==-2)return cloth(p);
    if(id==-3)return rail(p);
    V n=unit(p-balls[id].pos);
    F gloss=1;
    V paint=balls[id].color;
    if(real && id==0)paint=eight(n,{.005f,.004f,.003f},false);
    if(!real && id<2)paint=face(n,paint,id==1,gloss);
    if(id>1 && id%2==0 && fabsf(n.y)>.46f)paint=white*.89f;
    F key=clamp(dot(n,{-.46f,.84f,.28f}));
    F fill=clamp(dot(n,{.68f,.4f,.55f}));
    F rim=clamp(dot(n,{.71f,.55f,-.41f}));
    V illumination=V{1,.917f,.79f}*(.24f+.76f*key)+V{.46f,.72f,1}*(.11f+fill*.45f);
    V color=paint*illumination;
    F f=1-clamp(-dot(d,n)),fresnel=f*f*f*f;
    if(!real){
        color=color+V{.065f,.53f,.95f}*(sq(sq(rim))*gloss*.79f)
             + V{.91f,.22f,.13f}*(sq(sq(clamp(dot(n,{-.91f,.28f,-.21f}))))*gloss*.72f);
    }
    V r=d-n*(2*dot(d,n));
    V reflected=depth?room(p,r,true):trace(p+n*.001f,r,depth+1);
    color=color+reflected*(gloss*((real?.077f:.118f)+fresnel*.67f));
    if(real){
        // Subtle wear in the varnish, much stronger grazing reflections.
        F scuff=grain(floorf(n.x*611),floorf(n.z*661));
        color=color*(.937f+.118f*scuff);
    }
    return color*(.21f+.79f*ramp(p.y,-.35f,.48f));
}

unsigned char channel(F c){
    // Soft shoulder into display space.
    F v=clamp((c*(2.51f*c+.03f))/(c*(2.43f*c+.59f)+.14f));
    return (unsigned char)(255.0f*sqrtf(v)+.5f);
}
int main(int argc,char** argv){
    if(argc!=5)return 2;
#ifdef _WIN32
    _setmode(_fileno(stdout),_O_BINARY);
#endif
    F t=atof(argv[1]);
    int w=atoi(argv[2]),h=atoi(argv[3]),samples=atoi(argv[4]);
    if(w<1||h<1||samples<1)return 2;
    unsigned char *line=(unsigned char*)malloc(3*w);
    scene(t);
    for(int y=0;y<h;y++){
        for(int x=0;x<w;x++){
            V sum{};
            for(int i=0;i<samples;i++){
                F u=(x+rnd())/w-.5f,v=(h*.5f-y-rnd())/w;
                V ray=forward+(right*u+vertical*v)*field;
                F a=rnd()*6.283185f;
                V offset=(right*cosf(a)+vertical*sinf(a))*(aperture*sqrtf(rnd()));
                sum=sum+trace(eye+offset,unit(ray*focus-offset));
            }
            F vignette=1-.33f*(sq(x/(F)w-.5f)+sq(y/(F)h-.5f));
            V c=sum*(vignette*1.16f/samples);
            line[x*3]=channel(c.x);line[x*3+1]=channel(c.y);line[x*3+2]=channel(c.z);
        }
        fwrite(line,1,3*w,stdout);
    }
    free(line);
}
