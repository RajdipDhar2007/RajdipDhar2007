/* A small WebGL2 renderer for space scenes, shared by Project World and Bug Hunter. No dependencies, no image files:
   every planet is painted once into a texture when the page opens, then ray-traced as a sphere with bumps, clouds, air and rings. */
window.Space = canvas => {
'use strict';
const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance' });
if (!gl || !gl.getExtension('EXT_color_buffer_float')) return null;
gl.getExtension('OES_texture_float_linear');
const TAU = Math.PI * 2;

/* ---------------------------------------------------------------- shaders */
const HEAD = '#version 300 es\nprecision highp float;precision highp int;\n#define TAU 6.2831853\n';
const NOISE = `
vec3 h33(vec3 p){uvec3 q=uvec3(ivec3(floor(p)))*uvec3(1597334673u,3812015801u,2798796415u);uint n=q.x^q.y^q.z;uvec3 r=n*uvec3(1597334673u,3812015801u,2798796415u);r^=r>>16;r*=2654435769u;return vec3(r)/4294967295.;}
float noise(vec3 p){vec3 i=floor(p),f=p-i,u=f*f*f*(f*(f*6.-15.)+10.);
 #define G(o) dot(h33(i+o)*2.-1.,f-o)
 return mix(mix(mix(G(vec3(0)),G(vec3(1,0,0)),u.x),mix(G(vec3(0,1,0)),G(vec3(1,1,0)),u.x),u.y),mix(mix(G(vec3(0,0,1)),G(vec3(1,0,1)),u.x),mix(G(vec3(0,1,1)),G(vec3(1)),u.x),u.y),u.z);}
float fbm(vec3 p,int n){float s=0.,a=.5;for(int i=0;i<n;i++){s+=a*noise(p);p=p*2.03+17.1;a*=.5;}return s;}
float ridge(vec3 p,int n){float s=0.,a=.5,w=1.;for(int i=0;i<n;i++){float v=1.-abs(noise(p)*1.6);v*=v*w;w=clamp(v*1.6,0.,1.);s+=v*a;p=p*2.07+9.3;a*=.5;}return s;}
vec2 cell(vec3 p){vec3 i=floor(p),f=p-i;float a=9.,b=9.;for(int z=-1;z<=1;z++)for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec3 o=vec3(x,y,z);float d=length(o+h33(i+o)-f);if(d<a){b=a;a=d;}else if(d<b)b=d;}return vec2(a,b);}
`;
const QUAD = HEAD + 'out vec2 v;void main(){vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);v=p*.5+.5;gl_Position=vec4(p,0,1);}';

const bake = kind => HEAD + '#define KIND ' + kind + '\n' + NOISE + `
in vec2 v;layout(location=0)out vec4 o0;layout(location=1)out vec4 o1;
uniform vec3 seed,c[5];uniform vec4 opt;           // opt: sea level or roughness, ice, craters, detail
float crater(vec3 p,float s,float k){vec3 q=p*s,i=floor(q),f=q-i;float h=0.;for(int z=-1;z<=1;z++)for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec3 o=vec3(x,y,z),r=h33(i+o+seed);if(r.x>k)continue;float R=.16+.3*r.y*r.y,d=length(o+r-f)/R;if(d<1.7){float bowl=d*d*1.1-1.;float rim=.42*exp(-pow((d-1.)*4.2,2.));h+=R*((d<1.?bowl:0.)+rim)*1.1;}}return h;}
vec3 ramp(float x){x=clamp(x,0.,1.)*4.;vec3 a=mix(c[0],c[1],smoothstep(0.,1.,x));a=mix(a,c[2],smoothstep(1.,2.,x));a=mix(a,c[3],smoothstep(2.,3.,x));return mix(a,c[4],smoothstep(3.,4.,x));}
void main(){
 float lo=v.x*TAU,la=(v.y-.5)*3.14159265;vec3 n=vec3(cos(la)*cos(lo),sin(la),cos(la)*sin(lo)),p=n+seed;
 vec3 col=vec3(.5);float spec=0.,h=.5,cloud=0.,glow=0.,lat=abs(n.y);
 vec3 w=vec3(fbm(p*1.7+3.1,5),fbm(p*1.7+11.7,5),fbm(p*1.7+23.3,5));

#if KIND==0
  float base=fbm(p*1.35+w*1.25,9)*1.5+.5,mt=ridge(p*3.4+w*.8,8);
  h=base+.13*(mt-.35)*smoothstep(opt.x-.02,opt.x+.12,base);float land=smoothstep(opt.x-.004,opt.x+.004,h),up=(h-opt.x)/(1.-opt.x);
  float wet=fbm(p*2.6+w*2.+40.,6)*1.4+.5,arid=smoothstep(.1,.42,.5-abs(lat-.36)*1.5+(.5-wet)*.7);
  float shelf=smoothstep(opt.x-.12,opt.x,h);vec3 sea=mix(c[0],c[1],shelf*shelf*(.7+.6*fbm(p*9.,4)));
  vec3 veg=mix(c[2],c[2]*vec3(.5,.62,.5),smoothstep(.35,.75,wet)),dry=c[3]*(.8+.5*fbm(p*14.,5));
  vec3 gnd=mix(veg,dry,arid);gnd=mix(gnd,c[4]*(.55+.6*mt),smoothstep(.18,.42,up+.12*fbm(p*20.,4)));gnd*=.82+.5*fbm(p*32.,5)+.3*mt;
  float snow=smoothstep(opt.y,opt.y+.07,lat+.17*fbm(p*5.,5)+up*.5);
  col=mix(sea,gnd,land);col=mix(col,vec3(.86,.91,.96),snow*(land*.95+.05*shelf+smoothstep(opt.y+.06,opt.y+.12,lat+.1*fbm(p*7.,4))*.95*(1.-land)));spec=(1.-land)*(1.-snow);h=mix(opt.x,h,land);
  vec3 q=p*vec3(2.2,3.6,2.2)+w*2.6;float cl=fbm(q,8)+.42*fbm(p*7.+w*5.,6);cloud=smoothstep(.02,.46,cl+.09*sin(lat*9.));
  float pop=smoothstep(.02,.3,fbm(p*3.2+70.,5))*land*(1.-snow)*(1.-smoothstep(.14,.3,up)),g=fbm(p*70.,3),net=1.-smoothstep(0.,.09,abs(fbm(p*17.+w*3.,4)));
  glow=pop*(smoothstep(.12,.36,g)+.55*net*smoothstep(-.1,.2,g));

#elif KIND==1
  float y=n.y+.05*fbm(p*vec3(2.,5.,2.)+w*.8,6);
  vec3 q=vec3(n.x,0,n.z)*1.6+seed;float shear=fbm(q+vec3(0,y*7.,0),4);
  for(int i=0;i<3;i++){float t=fbm(vec3(n.xz*(3.+float(i)*3.),y*(16.+float(i)*13.))+seed+shear*2.2,5);y+=t*.021*(1.-lat*.5);}
  float st=0.;vec3 sc=vec3(0);for(int i=0;i<5;i++){vec3 r=h33(seed*31.+float(i)*7.3);float a=r.x*TAU,b=(r.y-.5)*1.05;vec3 k=vec3(cos(b)*cos(a),sin(b),cos(b)*sin(a));float R=.05+.13*r.z*(i==0?1.35:.6);vec3 d=n-k;float e=length(d*vec3(1,1.9,1))/R;if(e<1.6){float tw=(1.6-e)*2.6,sp=atan(d.y*1.9,dot(d,normalize(cross(vec3(0,1,0),k))));float m=smoothstep(1.35,.55,e);st=max(st,m*(.62+.5*sin(sp*2.+e*9.-tw+4.*shear)));y=mix(y,k.y+R*.32*sin(sp+e*4.),m*.75);}}
  float b=.5+.95*noise(vec3(0,y*4.6,0)+seed)+.62*noise(vec3(3.,y*12.,0)+seed)+.3*noise(vec3(5.,y*31.,0)+seed);
  float fine=fbm(vec3(n.xz*5.,y*58.)+seed+shear*3.,5);col=ramp(b+.17*fine);col*=.9+.42*fine;col=mix(col,mix(c[3],c[1],st),st*.42);col=mix(col,col*c[0]*1.3+col*.35,smoothstep(.72,1.,lat)*.65);
  h=.5+.10*fine+.09*st;

#elif KIND==2
  float b=fbm(p*1.5+w*1.1,9),r=ridge(p*2.6+w,8),cr=0.;
  if(opt.z>0.)cr=crater(n+w*.02,2.3,.5*opt.z)+crater(n+w*.02,5.1,.62*opt.z)*.8+crater(n,11.,.7*opt.z)*.6+crater(n,24.,.7*opt.z)*.5;
  float can=smoothstep(.05,.0,abs(fbm(p*1.15+w*.7+5.,6)))*opt.x;h=.5+b*.55+.2*(r-.35)*(1.-opt.z*.6)+cr*.62-can*.16;
  float tone=.5+b*1.25+.35*(r-.4)+.28*fbm(p*9.+w*2.,6);col=ramp(tone);col*=.86+.5*fbm(p*38.,5)+cr*.75;col=mix(col,c[0]*.8,can*.65);
  float dune=opt.w*smoothstep(.1,-.2,b)*sin((n.x*70.+n.y*160.+w.x*46.));col*=1.+.09*dune;h+=.012*dune;
  float ice=smoothstep(opt.y,opt.y+.05,lat+.1*fbm(p*5.,5));col=mix(col,vec3(.88,.89,.9),ice);
  cloud=smoothstep(.3,.75,fbm(p*vec3(2.,4.,2.)+w*2.,6)+.1)*.55*opt.w;

#elif KIND==3
  vec2 a=cell(p*2.5+w*.9),b=cell(p*6.3+w*1.5);float e=min(a.y-a.x,(b.y-b.x)*.8+.05),r=ridge(p*3.+w,8),m=fbm(p*2.2+8.,6);
  float hot=smoothstep(.13,.0,e+.06*fbm(p*22.,4)),pool=smoothstep(.16,.34,m+.08*fbm(p*12.,4));
  h=.45+.3*r+.35*min(e,.35)-pool*.22;col=ramp(.12+r*.5+.3*fbm(p*18.,5));col*=.9+.7*fbm(p*36.,4);glow=clamp(hot*(.55+.8*fbm(p*4.+3.,4)+.25)+pool*(.55+.75*fbm(p*15.+w*4.,5)),0.,1.);
  cloud=smoothstep(.2,.62,fbm(p*2.+w*2.6+90.,7))*.35;

#elif KIND==4
  float r=0.;for(int i=0;i<4;i++){float f=1.6+float(i)*1.9;float q=abs(fbm(p*f+w*(1.2-.2*float(i))+float(i)*13.,6));r=max(r,smoothstep(.030,.0,q)*(1.-.17*float(i)));}
  float b=fbm(p*2.+w,8),s=fbm(p*7.+w*2.,6);col=mix(c[0],c[1],smoothstep(-.3,.35,b+s*.4));col=mix(col,c[2],smoothstep(.05,.4,fbm(p*2.4+30.+w,6))*.55);col=mix(col,c[3],r*.72);col*=.94+.3*fbm(p*30.,5);
  h=.5+b*.2+.14*s-r*.13+crater(n,6.,.25)*.35;spec=.33*(1.-r);cloud=smoothstep(.25,.7,fbm(p*vec3(2.,3.,2.)+w*2.4,7))*.5;

#else
  float s=fbm(p*vec3(1.2,3.,1.2)+w*2.8,8),t=fbm(p*vec3(3.,8.,3.)+w*4.5+s*2.,7);col=ramp(.5+s*1.15+t*.6);col*=.94+.3*t;h=.5+.16*s+.08*t;
 
#endif
 o0=vec4(pow(clamp(col,0.,1.),vec3(.4545)),spec);o1=vec4(clamp(h,0.,1.),cloud,glow,1);
}`;

const SKY = HEAD + NOISE + `
in vec2 v;out vec4 o;uniform vec3 a,b;
void main(){float lo=v.x*TAU,la=(v.y-.5)*3.14159265;vec3 n=vec3(cos(la)*cos(lo),sin(la),cos(la)*sin(lo));
 vec3 w=vec3(fbm(n*1.6+5.,5),fbm(n*1.6+15.,5),fbm(n*1.6+25.,5));
 float band=exp(-pow((n.y*.92+n.x*.36+w.x*.22)*2.7,2.)),d=fbm(n*3.2+w*2.4,8),du=smoothstep(-.05,.35,fbm(n*4.6+w*3.+50.,8)+.12*band);
 float neb=band*(.42+1.5*max(d+.12,0.)),far=max(fbm(n*1.4+w*1.6+80.,7)+.04,0.);
 vec3 c=mix(a,b,smoothstep(-.6,.6,n.x+w.y))*neb*.26+vec3(.55,.53,.6)*neb*neb*.26;c+=mix(b,a,smoothstep(-.4,.5,n.z+w.z))*far*far*.5;
 c*=1.-du*.78*band;
 o=vec4(sqrt(max(c,0.)),1);}`;

const CAMV = 'uniform mat4 vp;uniform vec3 eye;';
const SKYDRAW = HEAD + `in vec2 v;out vec4 o;uniform sampler2D tex;uniform vec3 fwd,rt,up;uniform vec2 lens,off;uniform float gain;
void main(){vec2 q=((v*2.-1.)-off)*lens;vec3 d=normalize(fwd+rt*q.x+up*q.y);float u=atan(d.z,d.x)/TAU;vec2 k=vec2(fract(u),asin(clamp(d.y,-1.,1.))/3.14159265+.5);vec3 c=textureLod(tex,k,0.).rgb;o=vec4(c*c*gain,1);}`;

const BALLV = HEAD + CAMV + `uniform vec3 pos;uniform float half_;out vec3 w;
void main(){vec2 q=vec2(gl_VertexID&1,gl_VertexID>>1)*2.-1.;vec3 f=normalize(pos-eye),r=normalize(cross(f,vec3(0,1,0.0001))),u=cross(r,f);w=pos+(r*q.x+u*q.y)*half_;gl_Position=vp*vec4(w,1);}`;
const BALLF = HEAD + NOISE + CAMV + `
in vec3 w;out vec4 o;uniform vec3 pos,air,ringc,key,keyc,sun,sunc,hot;uniform mat3 rot;uniform float R,spin,bump,time,dim,clouds,fine,airk,rin,rout,rseed,lights,hi,sat;uniform sampler2D ta,tb;
float ringd(float r){if(r<rin||r>rout)return 0.;float x=(r-rin)/(rout-rin);float d=.62+.75*noise(vec3(x*9.,rseed,1.))+.5*noise(vec3(x*34.,rseed,2.))+.32*noise(vec3(x*120.,rseed,3.));
 d*=smoothstep(0.,.05,x)*smoothstep(1.,.95,x);d*=1.-.93*smoothstep(.028,.012,abs(x-.61));return clamp(d,0.,1.);}
float hitball(vec3 p,vec3 d){vec3 q=p-pos;float b=dot(q,d),m=dot(q,q)-b*b;return b<0.?smoothstep(R*R*.93,R*R*1.04,m):1.;}
vec3 aces(vec3 x){return x;}
void main(){
 vec3 d=normalize(w-eye),oc=eye-pos;float b=dot(oc,d),m=sqrt(max(dot(oc,oc)-b*b,0.)),px=length(vec2(dFdx(m),dFdy(m)))+1e-6;
 float cov=clamp((R-m)/px+.5,0.,1.);vec3 col=vec3(0);float al=0.,th=-b;
 vec3 axis=rot[1];float tr=1e9;vec4 rg=vec4(0);
 if(rout>0.){float den=dot(d,axis);tr=dot(pos-eye,axis)/den;if(tr>0.){vec3 q=eye+d*tr;float r=length(q-pos)/R,k=ringd(r);if(k>.001){vec3 L=normalize(sun-q);float sh=mix(.06,1.,hitball(q,L)),fw=pow(max(dot(d,L),0.),6.);vec3 K=normalize(key);
   float x=(r-rin)/(rout-rin);vec3 rc=ringc*(.72+.5*noise(vec3(x*21.,rseed,7.)))*mix(vec3(1.05,.98,.9),vec3(.86,.93,1.05),x);rg=vec4(rc*(sunc*(.5+1.3*fw)*sh+keyc*.62*mix(.1,1.,hitball(q,K))),k*.94);}}}
 if(cov>0.){
  float hh=sqrt(max(R*R-m*m,0.));th=-b-hh;vec3 P=eye+d*th,N=normalize(P-pos),n=transpose(rot)*N;
  float u0=atan(n.z,n.x)/TAU-spin,va=asin(clamp(n.y,-1.,1.))/3.14159265+.5,ua=fract(u0),ub=fract(u0+.5)-.5;vec2 ga=vec2(dFdx(ua),dFdy(ua)),gb=vec2(dFdx(ub),dFdy(ub));if(dot(ga,ga)>dot(gb,gb))ga=gb;
  vec2 dx=vec2(ga.x,dFdx(va)),dy=vec2(ga.y,dFdy(va)),uv=vec2(ua,va);dx=clamp(dx,-.02,.02);dy=clamp(dy,-.02,.02);
  vec4 A=textureGrad(ta,uv,dx,dy),B=textureGrad(tb,uv,dx,dy);vec3 alb=A.rgb*A.rgb;alb=mix(vec3(dot(alb,vec3(.3,.6,.1))),alb,sat);
  float gr=0.;if(fine>0.){vec3 q=vec3(cos(va*3.14159-1.5708)*cos(ua*TAU),sin(va*3.14159-1.5708),cos(va*3.14159-1.5708)*sin(ua*TAU));gr=fbm(q*70.,6);alb*=1.+fine*gr*1.5*(1.-A.a*.7);B.g=clamp(B.g+gr*fine*1.1*smoothstep(.02,.4,B.g),0.,1.);B.b*=.25+2.2*smoothstep(.0,.35,fbm(q*230.,3)+.12);}
  vec2 e=vec2(1./1024.,1./512.);float cl=max(cos((va-.5)*3.14159),.12);
  float hx=textureGrad(tb,uv+vec2(e.x,0),dx,dy).r-textureGrad(tb,uv-vec2(e.x,0),dx,dy).r,hy=textureGrad(tb,uv+vec2(0,e.y),dx,dy).r-textureGrad(tb,uv-vec2(0,e.y),dx,dy).r;
  vec3 E=normalize(vec3(-n.z,0,n.x)+1e-5),U=cross(E,n);U*=sign(U.y+1e-6);vec3 nb=normalize(n-bump*(E*hx/cl+U*hy)),Nb=rot*nb;
  vec3 L=normalize(sun-P),K=normalize(key),V=-d;
  float cs=clouds>0.?textureGrad(tb,uv+vec2(-time*.0016,0),dx,dy).g*clouds:0.,cshade=clouds>0.?textureGrad(tb,uv+vec2(-time*.0016,0)+vec2(.004,.004),dx,dy).g*clouds:0.;
  float soft=.04+.12*airk,g1=dot(N,L),wr1=clamp((g1+soft)/(1.+soft),0.,1.),l1=clamp(dot(Nb,L),0.,1.)*smoothstep(-soft,soft*1.5,g1),l2=clamp(dot(Nb,K),0.,1.)*smoothstep(-.05,.1,dot(N,K));
  float rs=1.;if(rout>0.){float t=dot(pos-P,axis)/dot(L,axis);if(t>0.)rs=1.-.8*ringd(length(P+L*t-pos)/R);}
  vec3 li=sunc*l1*rs+keyc*l2+vec3(.010,.012,.018);col=alb*li*(1.-.55*cshade);
  vec3 H1=normalize(L+V),H2=normalize(K+V);float fr=pow(1.-max(dot(N,V),0.),5.);
  col+=A.a*(1.-cs)*(sunc*pow(max(dot(N,H1),0.),190.)*1.1*smoothstep(0.,.2,g1)+keyc*(pow(max(dot(N,H2),0.),150.)*.35+fr*.10));
  col=mix(col,(sunc*wr1*rs+keyc*clamp(dot(N,K)*.8+.2,0.,1.))*vec3(.93,.95,1.)*(.62+.38*cs),cs);
  float night=1.-smoothstep(-.1,.22,g1+.75*dot(N,K)*step(1.2,dot(keyc,vec3(1))));col+=max(lights,0.)*B.b*night*(1.-cs*.8)*hot;
  if(lights<0.)col+=-lights*B.b*mix(hot*.55,hot*vec3(1.25,1.6,2.),B.b*B.b)*(.82+.18*sin(time*1.7+uv.x*40.+uv.y*31.));
  float lim=pow(1.-max(dot(N,V),0.),2.6);col+=air*airk*lim*(sunc*wr1*1.15+keyc*(.35+.65*clamp(dot(N,K),0.,1.))*.9);
  col+=hi*lim*vec3(1.,.55,.2);al=cov;
 }
 if(cov<1.&&airk>0.){vec3 q=eye+d*(-b),N=normalize(q-pos);float x=max(m/R-1.,0.),k=exp(-x*(44.-12.*airk))*airk*.46;float li1=smoothstep(-.35,.6,dot(N,normalize(sun-q))),li2=.35+.65*clamp(dot(N,normalize(key)),0.,1.);
  vec3 g=air*k*(sunc*li1+keyc*li2*.8);float ga=clamp(k*.55,0.,1.);col=col*al+g*(1.-al);al=al+(1.-al)*ga;}else col*=al;
 if(hi>0.&&cov<1.){float x=max(m/R-1.,0.);col+=hi*exp(-x*16.)*vec3(1.,.5,.16)*.8*(1.-cov);}
 if(rg.a>0.){vec3 rp=rg.rgb*rg.a;if(tr<th||cov<=0.){col=col*(1.-rg.a)+rp;al=al+(1.-al)*rg.a;}else{col+=rp*(1.-al);al+=(1.-al)*rg.a;}}
 al*=1.;col*=dim;if(max(al,max(col.r,col.g))<.003)discard;
 vec3 z=eye+d*max(min(th,rg.a>0.&&cov<=0.?tr:th),.01);vec4 cp=vp*vec4(z,1);gl_FragDepth=clamp(cp.z/cp.w*.5+.5,0.,1.);o=vec4(col,al);
}`;

const SUNF = HEAD + NOISE + CAMV + `in vec3 w;out vec4 o;uniform vec3 pos;uniform float R,time;
void main(){vec3 d=normalize(w-eye),oc=eye-pos;float b=dot(oc,d),m=sqrt(max(dot(oc,oc)-b*b,0.)),x=m/R;vec3 c=vec3(0);float al=0.,th=-b;
 vec3 q=normalize(eye+d*(-b)-pos);
 if(x<1.){th=-b-sqrt(R*R-m*m);vec3 n=normalize(eye+d*th-pos);float mu=dot(n,-d);vec3 p=n*3.4;vec3 ww=vec3(noise(p+time*.09),noise(p+9.-time*.07),noise(p+19.));
  float g=fbm(n*7.+ww*1.5+vec3(0,time*.05,0),5),f=1.-abs(noise(n*15.+ww*3.-time*.12)),sp=smoothstep(.33,.5,fbm(n*2.1+4.+time*.01,4));
  float k=.62+1.25*g+.42*f*f;k*=1.-.75*sp;c=mix(vec3(1.,.16,.015),mix(vec3(1.,.44,.07),vec3(1.,.84,.46),smoothstep(.55,1.25,k)),smoothstep(.12,.75,k));c*=(.5+1.5*k)*mix(.30,1.,pow(mu,.7))*.92;al=smoothstep(1.,.985,x);c*=al;}
 float e=max(x-1.,0.);float ray=fbm(q*4.+vec3(0,0,time*.06),4),r2=noise(q*13.+time*.1);
 float co=exp(-e*5.4)*(.75+.75*ray)+.34*exp(-e*1.7)*(.8+.7*ray+.2*r2)+.05*exp(-e*.62);co*=smoothstep(4.4,1.8,x)*smoothstep(.05,.45,-b/length(oc));
 c+=(1.-al)*co*vec3(1.,.42,.11)*.62;if(max(c.r,al)<.002)discard;vec4 cp=vp*vec4(eye+d*th,1);gl_FragDepth=clamp(cp.z/cp.w*.5+.5,0.,1.);o=vec4(c,al);}`;

const STARV = HEAD + CAMV + `layout(location=0)in vec4 a;layout(location=1)in vec4 b;uniform float time,px,cap,fade;out vec4 c;out float soft;
void main(){vec3 p=a.xyz;if(b.w>0.){float r=length(p.xz),t=time*.9/(6.+r)*1.;float s=sin(t),k=cos(t);p.xz=mat2(k,s,-s,k)*p.xz;}
 vec4 q=vp*vec4(b.w>0.?p:p+eye,1);float D=b.w>0.?q.w:60.;gl_Position=q;float s=a.w*px/D;soft=step(1.5,b.w);float lim=soft>0.?cap:9.*px/900.;gl_PointSize=clamp(s,1.3,lim);
 float k=min(1.,(s*s)/(1.69));c=vec4(b.rgb*k*(b.w>0.?fade:1.)*smoothstep(1.5,9.,D),1);if(b.w<=0.)c.rgb*=.75+.25*sin(time*(1.+a.w)+a.x*9.);if(soft>0.)c.rgb*=smoothstep(3.,16.,D);}`;
const STARF = HEAD + 'in vec4 c;in float soft;out vec4 o;void main(){vec2 q=gl_PointCoord*2.-1.;float d=dot(q,q);if(d>1.)discard;float k=soft>0.?(1.-d)*(1.-d):exp(-d*3.6)*(1.-d*d);o=vec4(c.rgb*k,0);}';

const ROCKV = HEAD + CAMV + `layout(location=0)in vec3 p;layout(location=1)in vec4 a;layout(location=2)in vec4 b;uniform float time;out vec3 n,w,q;out float tone;
mat3 ro(vec3 k,float t){float c=cos(t),s=sin(t);vec3 a=k*(1.-c);return mat3(a.x*k+vec3(c,s*k.z,-s*k.y),a.y*k+vec3(-s*k.z,c,s*k.x),a.z*k+vec3(s*k.y,-s*k.x,c));}
void main(){float A=a.x+(a.w>0.?time*.02*a.w:0.);vec3 c=a.w>0.?vec3(cos(A)*a.y,a.z,sin(A)*a.y):a.xyz;mat3 r=ro(normalize(b.xyz+.001),time*(.25+.6*fract(b.x*7.))+b.y*9.);vec3 s=vec3(1.,.72+.5*fract(b.y*5.),.8+.4*fract(b.z*3.));q=p*s+b.xyz*7.;w=c+r*(p*s)*b.w;n=r*normalize(p/s);tone=fract(b.z*11.);gl_Position=vp*vec4(w,1);}`;
const ROCKF = HEAD + NOISE + CAMV + `in vec3 n,w,q;in float tone;out vec4 o;uniform vec3 sun,sunc,key,keyc;uniform float dim;
void main(){vec3 g=vec3(fbm(q*4.,3),fbm(q*4.+9.,3),fbm(q*4.+18.,3));vec3 N=normalize(n+g*.9),L=normalize(sun-w);float t=.5+fbm(q*2.,3);vec3 a=mix(vec3(.17,.14,.12),vec3(.36,.30,.24),t*.7+tone*.4);
 o=vec4(a*(sunc*max(dot(N,L),0.)*.8+keyc*max(dot(N,normalize(key)),0.)+.012)*dim,1);}`;

const LINEV = HEAD + CAMV + 'layout(location=0)in vec3 p;layout(location=1)in vec4 col;out vec4 c;void main(){gl_Position=vp*vec4(p,1);c=col;}', LINEF = HEAD + 'in vec4 c;out vec4 o;void main(){o=vec4(c.rgb*c.a,0);}';

const DOWN = HEAD + 'in vec2 v;out vec4 o;uniform sampler2D tex;uniform vec2 px;uniform float cut;void main(){vec3 c=vec3(0);for(int i=0;i<4;i++){vec2 k=vec2(i&1,i>>1)*2.-1.;c+=min(texture(tex,v+k*px).rgb,vec3(24.));}c*=.25;if(cut>0.){float l=max(c.r,max(c.g,c.b));c*=smoothstep(cut*.55,cut*1.6,l);}o=vec4(c,1);}';
const UPS = HEAD + 'in vec2 v;out vec4 o;uniform sampler2D tex;uniform vec2 px;uniform float k;void main(){vec3 c=texture(tex,v).rgb*4.;for(int i=0;i<4;i++){vec2 q=vec2(i&1,i>>1)*2.-1.;c+=texture(tex,v+q*px).rgb*2.;c+=texture(tex,v+(i<2?vec2(q.x,0):vec2(0,q.x))*px*1.4).rgb;}o=vec4(c/16.*k,1);}';
const FINAL = HEAD + `in vec2 v;out vec4 o;uniform sampler2D tex,blo;uniform float time,expo,vig;uniform vec2 px;
float r(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
void main(){vec3 c=texture(tex,v).rgb+texture(blo,v).rgb*.36;vec2 q=v-.5;c*=expo*(1.-vig*dot(q,q)*1.5);c=clamp(c*(2.51*c+.03)/(c*(2.43*c+.59)+.14),0.,1.);c=pow(c,vec3(.4545));c+=(r(gl_FragCoord.xy+fract(time)*61.)-.5)/160.;o=vec4(c,1);}`;

const par = gl.getExtension('KHR_parallel_shader_compile'), P = {};
function start(name, vs, fs) {
  if (P[name]) return P[name]; const p = gl.createProgram(), sh = [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].map(([t, s]) => { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); gl.attachShader(p, h); return h; });
  gl.linkProgram(p); return P[name] = { p, sh };
}
function use(name, vs, fs) {
  const e = start(name, vs, fs);
  if (!e.set) {
    if (!gl.getProgramParameter(e.p, gl.LINK_STATUS)) throw Error(name + ': ' + (e.sh.map(h => gl.getShaderInfoLog(h)).join(' ') || gl.getProgramInfoLog(e.p)));
    const u = {}; for (let i = 0; i < gl.getProgramParameter(e.p, gl.ACTIVE_UNIFORMS); i++) { const a = gl.getActiveUniform(e.p, i); u[a.name.replace(/\[0\]$/, '')] = [gl.getUniformLocation(e.p, a.name), a.type]; }
    const F = { [gl.FLOAT]: (l, x) => gl.uniform1f(l, x), [gl.FLOAT_VEC2]: (l, x) => gl.uniform2fv(l, x), [gl.FLOAT_VEC3]: (l, x) => gl.uniform3fv(l, x), [gl.FLOAT_VEC4]: (l, x) => gl.uniform4fv(l, x), [gl.FLOAT_MAT3]: (l, x) => gl.uniformMatrix3fv(l, false, x), [gl.FLOAT_MAT4]: (l, x) => gl.uniformMatrix4fv(l, false, x) };
    e.set = o => { for (const k in o) if (u[k]) (F[u[k][1]] || ((l, x) => gl.uniform1i(l, x)))(u[k][0], o[k]); };
  }
  gl.useProgram(e.p); return e;
}
/* begin compiling everything a page needs; returns a function that tells how much is done, 0 to 1 */
function warm(kinds) {
  const L = [...new Set(kinds)].map(k => start('bake' + KIND[k], QUAD, bake(KIND[k]))).concat([['sky', QUAD, SKY], ['skydraw', QUAD, SKYDRAW], ['star', STARV, STARF], ['rock', ROCKV, ROCKF], ['line', LINEV, LINEF], ['ball', BALLV, BALLF], ['sun', BALLV, SUNF], ['down', QUAD, DOWN], ['up', QUAD, UPS], ['final', QUAD, FINAL]].map(a => start(...a)));
  return () => par ? L.filter(e => gl.getProgramParameter(e.p, par.COMPLETION_STATUS_KHR)).length / L.length : 1;
}
const none = gl.createVertexArray();
const tex = (w, h, fmt, type, internal, mip, wrap) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, internal, w, h, 0, fmt, type, null); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap ? gl.REPEAT : gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return t; };
const bind = (i, t) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); };
const tri = () => { gl.bindVertexArray(none); gl.drawArrays(gl.TRIANGLES, 0, 3); };
const rgb = h => [1, 3, 5].map(i => Math.pow(parseInt(h.slice(i, i + 2), 16) / 255, 2.2));
const aniso = gl.getExtension('EXT_texture_filter_anisotropic');

/* ---------------------------------------------------------------- planets */
const KIND = { terra: 0, gas: 1, rock: 2, lava: 3, ice: 4, haze: 5 };
/* spec: kind, seed, colors (5), r; optional sea, cap, craters, dunes, bump, clouds, air, airk, tilt, ring {in, out, color}, lights, hot, size */
function planet(s) {                                               // paints one planet; call it once per frame to keep a page responsive
  const w = s.size || 1024, h = w / 2, a = tex(w, h, gl.RGBA, gl.UNSIGNED_BYTE, gl.RGBA8, true, true), b = tex(w, h, gl.RGBA, gl.UNSIGNED_BYTE, gl.RGBA8, true, true), f = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, a, 0); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT1, gl.TEXTURE_2D, b, 0); gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]);
  gl.viewport(0, 0, w, h); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
  const k = s.seed, p = use('bake' + KIND[s.kind], QUAD, bake(KIND[s.kind]));
  p.set({ seed: [Math.sin(k * 12.9) * 9, Math.sin(k * 78.2) * 9, Math.sin(k * 37.7) * 9], c: s.colors.flatMap(rgb), opt: [s.sea ?? s.canyons ?? .5, s.cap ?? 2, s.craters ?? 0, s.dunes ?? 0] });
  tri(); gl.deleteFramebuffer(f);
  for (const t of [a, b]) { gl.bindTexture(gl.TEXTURE_2D, t); gl.generateMipmap(gl.TEXTURE_2D); if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, 8); }
  const [x, z] = s.tilt || [.2, .1], cx = Math.cos(x), sx = Math.sin(x), cz = Math.cos(z), sz = Math.sin(z);
  return { ...s, a, b, pos: [0, 0, 0], spin: 0, dim: 1, hi: 0, rot: [cz, sz, 0, -sz * cx, cz * cx, sx, sz * sx, -cz * sx, cx], airc: rgb(s.air || '#88AAFF'), ringc: s.ring ? rgb(s.ring.color) : [0, 0, 0], hotc: rgb(s.hot || '#FFB35C') };
}

/* ---------------------------------------------------------------- stars, galaxy, rocks */
let seed = 7; const rnd = () => { seed = seed * 16807 % 2147483647; return seed / 2147483647; }, gauss = () => (rnd() + rnd() + rnd() + rnd() - 2) * 1.2;
const buffer = (data, layout) => { const v = gl.createVertexArray(); gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW); const st = layout.reduce((n, x) => n + x) * 4; let o = 0; layout.forEach((n, i) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, st, o); o += n * 4; }); return { v, n: data.length * 4 / st }; };
let backdrop, spiral, sky;
function heavens({ warm = '#FF7A2B', cold = '#2A7F6A', size = 2048 } = {}) {
  sky = tex(size, size / 2, gl.RGBA, gl.UNSIGNED_BYTE, gl.RGBA8, false, true); const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, sky, 0); gl.viewport(0, 0, size, size / 2); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
  use('sky', QUAD, SKY).set({ a: rgb(warm), b: rgb(cold) }); tri(); gl.deleteFramebuffer(f);
  const d = []; for (let i = 0; i < 9000; i++) { const z = rnd() * 2 - 1, a = rnd() * TAU, r = Math.sqrt(1 - z * z) * 900, m = Math.pow(rnd(), 9), k = .16 + 1.4 * m, c = [[1, .83, .66], [1, 1, 1], [.72, .84, 1], [1, .93, .84]][rnd() * 4 | 0]; d.push(Math.cos(a) * r, z * 900, Math.sin(a) * r, .05 + .22 * m, c[0] * k, c[1] * k, c[2] * k, 0); }
  backdrop = buffer(d, [4, 4]);
}
/* the galaxy: a warm heart, white arms and green outskirts, with clouds of dust between them */
function galaxy({ stars = 60000, clouds = 420, inner = 19, outer = 95 } = {}) {
  const d = [], mix = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k), W = [1, .52, .2], I = [1, .95, .9], G = [.35, .95, .62], B = [.6, .75, 1];
  const arm = (r, k) => k * TAU / 4 + Math.log(r / 9) * 2.35;
  for (let i = 0; i < stars + clouds; i++) {
    const big = i >= stars, u = Math.pow(rnd(), big ? .9 : .72), r = inner + (outer - inner) * u, on = big || rnd() < .74, a = on ? arm(r, rnd() * 4 | 0) + gauss() * (.20 + .06 * rnd()) : rnd() * TAU, y = gauss() * (big ? .9 : 1.5) * (1 - .45 * u);
    const k = clampf((r - inner) / (outer - inner)); let c = k < .4 ? mix(W, I, k / .4) : mix(I, G, (k - .4) / .6); if (!big && rnd() < .16) c = rnd() < .5 ? B : [1, .5, .55];
    const m = Math.pow(rnd(), 5), g = big ? .004 + .006 * rnd() : .16 + 1.5 * m; d.push(Math.cos(a) * r, y, Math.sin(a) * r, big ? 7 + 11 * rnd() : .055 + .13 * m, c[0] * g, c[1] * g, c[2] * g, big ? 2 : 1);
  }
  spiral = buffer(d, [4, 4]);
}
const clampf = v => Math.max(0, Math.min(1, v));
let rockMesh;
function rocks(list) {                                             // list of [a, b, c, orbit speed or 0, axis x, y, z, size]
  if (!rockMesh) {
    const t = (1 + Math.sqrt(5)) / 2; let V = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]], F = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
    const nrm = v => { const l = Math.hypot(...v); return v.map(x => x / l); }; V = V.map(nrm);
    for (let i = 0; i < 2; i++) { const M = {}, mid = (a, b) => { const k = a < b ? a + '_' + b : b + '_' + a; if (!(k in M)) { M[k] = V.length; V.push(nrm(V[a].map((x, j) => x + V[b][j]))); } return M[k]; }; F = F.flatMap(([a, b, c]) => { const x = mid(a, b), y = mid(b, c), z = mid(c, a); return [[a, x, z], [b, y, x], [c, z, y], [x, y, z]]; }); }
    V = V.map(v => { const k = 1 + .22 * Math.sin(v[0] * 3.1 + 1) * Math.sin(v[1] * 4.3) + .15 * Math.sin(v[2] * 6.1 + 2) - .16 * Math.max(0, Math.sin(v[0] * 5 + v[1] * 3)); return v.map(x => x * k); });
    rockMesh = F.flatMap(f => f.flatMap(i => V[i]));
  }
  const b = buffer(rockMesh, [3]); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(list.flat()), gl.STATIC_DRAW);
  for (const [i, o] of [[1, 0], [2, 16]]) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, 32, o); gl.vertexAttribDivisor(i, 1); }
  return { v: b.v, n: b.n, count: list.length };
}
const belt = (n, r, width, size = .1) => rocks(Array.from({ length: n }, () => [rnd() * TAU, r + gauss() * width, gauss() * width * .28, (rnd() < .5 ? .8 : 1.1), rnd() - .5, rnd() - .5, rnd() - .5, size * (.25 + Math.pow(rnd(), 4) * 2)]));
const lines = pts => buffer(pts, [3, 4]);

/* ---------------------------------------------------------------- targets */
let W = 1, H = 1, scene, sceneF, depth, chain = [];
function resize(w, h) {
  if (w === W && h === H && scene) return; W = canvas.width = w; H = canvas.height = h;
  for (const t of [scene, ...chain.map(c => c.t)]) if (t) gl.deleteTexture(t); if (depth) gl.deleteRenderbuffer(depth); for (const f of [sceneF, ...chain.map(c => c.f)]) if (f) gl.deleteFramebuffer(f);
  const mk = (w, h) => { const t = tex(w, h, gl.RGBA, gl.HALF_FLOAT, gl.RGBA16F), f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { t, f, w, h }; };
  const s = mk(w, h); scene = s.t; sceneF = s.f; depth = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, depth); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, depth);
  chain = []; for (let i = 0, a = w, b = h; i < 6 && Math.min(a, b) > 8; i++) { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); chain.push(mk(a, b)); }
}

/* ---------------------------------------------------------------- camera: eye, target, focal length in units of half the height, picture offset */
function look(eye, at, f, off = [0, 0]) {
  const nrm = v => { const l = Math.hypot(...v) || 1; return v.map(x => x / l); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const z = nrm(at.map((v, i) => v - eye[i])), x = nrm(cross(z, [0, 1, 0])), y = cross(x, z), asp = W / H, n = .1, F = 1200, A = (F + n) / (F - n), B = -2 * F * n / (F - n), fx = f / asp;
  const vp = [0, 1, 2].flatMap(i => [x[i] * fx + z[i] * off[0], y[i] * f + z[i] * off[1], z[i] * A, z[i]]).concat([-dot(x, eye) * fx - dot(z, eye) * off[0], -dot(y, eye) * f - dot(z, eye) * off[1], -dot(z, eye) * A + B, -dot(z, eye)]);
  const cam = { eye, vp, fwd: z, rt: x, up: y, f, off, lens: [asp / f, 1 / f] };
  cam.at = p => { const q = [0, 1, 3].map(k => vp[k] * p[0] + vp[4 + k] * p[1] + vp[8 + k] * p[2] + vp[12 + k]); return [(q[0] / q[2] + 1) / 2, (1 - q[1] / q[2]) / 2, q[2]]; };       // 0..1 across the picture, and depth
  return cam;
}

/* ---------------------------------------------------------------- one picture */
function draw(cam, o) {
  const sun = o.sun || [0, 0, 0], sunc = o.sunc || [2.0, 1.82, 1.6], key = o.key || [cam.up[0] * .75 - cam.rt[0] * .7 - cam.fwd[0], cam.up[1] * .75 - cam.rt[1] * .7 - cam.fwd[1], cam.up[2] * .75 - cam.rt[2] * .7 - cam.fwd[2]], keyc = o.keyc || [.60, .63, .70], t = o.time || 0, L = { sun, sunc, key, keyc, time: t, vp: cam.vp, eye: cam.eye };
  gl.bindFramebuffer(gl.FRAMEBUFFER, sceneF); gl.viewport(0, 0, W, H); gl.depthMask(true); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); bind(0, sky); use('skydraw', QUAD, SKYDRAW).set({ tex: 0, fwd: cam.fwd, rt: cam.rt, up: cam.up, lens: cam.lens, off: cam.off, gain: o.gain ?? .34 }); tri();
  const pts = (b, fade = 1) => { use('star', STARV, STARF).set({ ...L, px: H * cam.f * .5, cap: H * .42, fade }); gl.bindVertexArray(b.v); gl.drawArrays(gl.POINTS, 0, b.n); };
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); pts(backdrop);
  gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL);
  if (o.rocks) { gl.disable(gl.BLEND); use('rock', ROCKV, ROCKF).set({ ...L, dim: 1 }); for (const r of o.rocks) { gl.bindVertexArray(r.v); gl.drawArraysInstanced(gl.TRIANGLES, 0, r.n, r.count); } gl.enable(gl.BLEND); }
  gl.depthMask(false); if (o.galaxy !== undefined && spiral) pts(spiral, o.galaxy); if (o.lines) { use('line', LINEV, LINEF).set(L); for (const l of o.lines) { gl.bindVertexArray(l.v); gl.drawArrays(gl.LINES, 0, l.n); } }
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.bindVertexArray(none);
  const far = p => (p[0] - cam.eye[0]) * cam.fwd[0] + (p[1] - cam.eye[1]) * cam.fwd[1] + (p[2] - cam.eye[2]) * cam.fwd[2];
  const around = (p, k) => { const R = p.r * k, D = Math.hypot(...p.pos.map((v, i) => v - cam.eye[i])); return D > R * 1.02 ? R / Math.sqrt(1 - (R / D) ** 2) : R * 40; };            // half the width of a card that hides a ball of k radii
  const all = (o.planets || []).map(p => [far(p.pos), p]); if (o.star) all.push([far(o.star.pos), o.star]); all.sort((a, b) => b[0] - a[0]);
  for (const [z, p] of all) {
    if (z < -p.r * 3 || (z < .3 && !p.near)) continue;
    if (p === o.star) { use('sun', BALLV, SUNF).set({ ...L, pos: p.pos, R: p.r, half_: around(p, 4.5) }); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); continue; }
    bind(0, p.a); bind(1, p.b);
    use('ball', BALLV, BALLF).set({ ...L, pos: p.pos, R: p.r, half_: around(p, Math.max(p.ring ? p.ring.out * 1.02 : 1.3, 1.3)), ta: 0, tb: 1, rot: p.rot, spin: p.spin, bump: p.bump ?? 9, air: p.airc, airk: p.airk ?? .5, clouds: p.clouds ?? 0, fine: p.fine ?? 0, rin: p.ring ? p.ring.in : 0, rout: p.ring ? p.ring.out : 0, rseed: p.seed, ringc: p.ringc, lights: p.lights ?? 0, hot: p.hotc, dim: p.dim, hi: p.hi, sat: p.sat ?? 1 });
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
  // glow, as in a camera: ever smaller copies of the bright parts, added up again
  gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND); let src = { t: scene, w: W, h: H };
  chain.forEach((c, i) => { gl.bindFramebuffer(gl.FRAMEBUFFER, c.f); gl.viewport(0, 0, c.w, c.h); bind(0, src.t); use('down', QUAD, DOWN).set({ tex: 0, px: [.5 / src.w * 1.5, .5 / src.h * 1.5], cut: i ? 0 : (o.cut ?? 1) }); tri(); src = c; });
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
  for (let i = chain.length - 1; i > 0; i--) { const c = chain[i], d = chain[i - 1]; gl.bindFramebuffer(gl.FRAMEBUFFER, d.f); gl.viewport(0, 0, d.w, d.h); bind(0, c.t); use('up', QUAD, UPS).set({ tex: 0, px: [1 / c.w, 1 / c.h], k: .72 }); tri(); }
  gl.disable(gl.BLEND); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); bind(0, scene); bind(1, chain[0].t); use('final', QUAD, FINAL).set({ tex: 0, blo: 1, time: t, expo: o.expo ?? 1, vig: o.vig ?? .55 }); tri();
}
return { gl, warm, planet, heavens, galaxy, belt, rocks, lines, resize, look, draw, get w() { return W; }, get h() { return H; } };
};
