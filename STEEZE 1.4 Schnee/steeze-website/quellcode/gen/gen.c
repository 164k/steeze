#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#ifndef N
#define N 1024
#endif
#define C 10.0f
static float h[N*N],gl[N*N]; static int sd;
static float hs(int x,int y){unsigned n=x*374761393u+y*668265263u+sd*1274126177u;n=(n^(n>>13))*1274126177u;return ((n^(n>>16))&0xffffff)/16777215.f;}
static float vn(float x,float y){int i=floorf(x),j=floorf(y);x-=i;y-=j;x=x*x*x*(x*(x*6-15)+10);y=y*y*y*(y*(y*6-15)+10);float a=hs(i,j),b=hs(i+1,j),c=hs(i,j+1),d=hs(i+1,j+1);return (a+(b-a)*x+(c-a)*y+(a-b-c+d)*x*y)*2-1;}
static float fbm(float x,float y,int o){float s=0,a=.5;while(o--){s+=a*vn(x,y);float t=x*1.6f-y*1.2f;y=x*1.2f+y*1.6f;x=t;a*=.5;}return s;}
static float rid(float x,float y,int o){{float a=x*.79f-y*.61f;y=x*.61f+y*.79f;x=a;x+=.45f*vn(x*.9f+31,y*.9f);y+=.45f*vn(x*.9f+7,y*.9f+50);}float s=0,a=.5,p=1;while(o--){float n=1-fabsf(vn(x,y));n*=n;s+=a*n*p;p=n;float t=x*1.6f-y*1.2f;y=x*1.2f+y*1.6f;x=t;a*=.5;}return s;}
static float ss(float a,float b,float x){x=(x-a)/(b-a);if(x<0)x=0;if(x>1)x=1;return x*x*(3-2*x);}
static float mx(float a,float b,float k){float t=.5f+.5f*(a-b)/k;if(t<0)t=0;if(t>1)t=1;return b+(a-b)*t+k*t*(1-t);}
int main(int c,char**v){ /* L drop left right valley seed glacier nc (A wl ph)* np (x z h r t)* out */
 int k=1;float L=atof(v[k++]),D=atof(v[k++]),lf=atof(v[k++]),rt=atof(v[k++]),va=atof(v[k++]);sd=atoi(v[k++]);int G=atoi(v[k++]);char*pf=v[k++];int np=atoi(v[k++]);static float pk[60][5];for(int i=0;i<np;i++)for(int j=0;j<5;j++)pk[i][j]=atof(v[k++]);
 static float P[N],cx[N],corr[N*N]; FILE*q0=fopen(pf,"rb"); if(fread(P,4,N,q0)!=N||fread(cx,4,N,q0)!=N)return 1; fclose(q0);
 #pragma omp parallel for
 for(int j=0;j<N;j++)for(int i=0;i<N;i++){float x=-N*C/2+i*C,z=-3000+j*C,d=x-cx[j],ad=fabsf(d);
  float wx=x+260*fbm(x/900,z/900,3),wz=z+260*fbm(x/900+9,z/900+4,3);
  float b=P[j]; if(z>L)b=-D-(z-L)*.03f;
  float side=(d<0?rt:lf); /* left = +x */
  float s=ss(120,1300,ad); float m=b+side*s+ (s*(side<0?.55f:1))*330*(rid(wx/1500,wz/1500,7)-.32f)*(1+1.3f*ss(900,2600,ad)*(L>6000))+60*fbm(x/300,z/300,5)*ss(60,400,ad);
  float vf=-D+va*.35f; float beyond=ss(L+100,L+1300,z); float vl=vf+90*fbm(x/700,z/700,4)+ 520*rid(wx/2300+3,wz/2300,7)*ss(L+900,L+3000,z);
  m=m*(1-beyond)+vl*beyond; if(m<vf-120)m=vf-120+ (m-vf+120)*.15f;
  for(int q=0;q<np;q++){float px=wx*.55f+x*.45f-pk[q][0],pz=wz*.55f+z*.45f-pk[q][1],H=pk[q][2],R=pk[q][3];int T=pk[q][4];float r=sqrtf(px*px+pz*pz)/R,a=atan2f(pz,px),y;
   if(r>2.6f)continue; int pj=(pk[q][1]+3000)/C; float base=(pk[q][1]<L+600&&L>3000? P[pj<N?pj:N-1]-260:vf-100);float full=H-base;
   if(T==1){ px=x-pk[q][0]+30*fbm(x/200,z/200,3);pz=z-pk[q][1]+30*fbm(x/200+5,z/200,3); float c1=cosf(.62f),s1=sinf(.62f);float u=px*c1-pz*s1,w=px*s1+pz*c1; u+=150*ss(.62f,1.f,1-r);w+=60*ss(.7f,1.f,1-r); float e=fmaxf(fabsf(u),fabsf(w))*.72f+.28f*(fabsf(u)+fabsf(w))*.8f; e/=R; float t=1-e*1.02f; if(t<0)t=0; /* steep head on shoulders */
     y=base+full*(.62f*t+.38f*powf(t,2.6f)+.035f*ss(.70f,.78f,t)*(1-ss(.78f,1.f,t))); y+=110*(rid(x/520,z/520,5)-.4f)*ss(0,.3f,t)*(1-.6f*ss(.6f,1,t)); }
   else if(T==2){ float rr=sqrtf((x-pk[q][0])*(x-pk[q][0])+(z-pk[q][1])*(z-pk[q][1]))/R; y=base+full*(expf(-rr*2.1f)*1.12f-.06f); if(rr<.05f)y-=60*(1-rr/.05f); y+=22*sinf(a*23+4*fbm(x/500,z/500,3))*ss(.02f,.2f,rr)*ss(1,.4f,rr); }
   else if(T==3){ float rg=rid(wx/1500,wz/1500,8);y=base+full*(1-ss(0,1.15f,r)*.98f)*(.86f+.22f*rg)+330*(rg-.4f)*ss(.08f,.4f,r); }
   else if(T==4){ float t=fmaxf(0,1-r); y=base+full*(.55f*ss(0,1,t*1.0f)+.45f*powf(t,2.2f))+260*(rid(x/260,z/260,6)-.35f)*ss(0,.35f,t); }
   else if(T==5){ float t=fmaxf(0,1-r*.9f); y=base+full*.95f*ss(0,.8f,t)+260*(rid(wx/1400,wz/1400,7)-.4f)*ss(0,.4f,t);}
   else { float rg=rid(wx/1300+q,wz/1300,8); float fc=1+.22f*cosf(a*4+q*1.7f)+.1f*cosf(a*7+q); float t=fmaxf(0,1-r*.82f*fc); y=base+full*powf(t,1.25f)*(.80f+.34f*rg)+ 190*(rg-.4f)*ss(0,.5f,t); }
   {float yy=mx(m,y,70); float at=z<L+900? ss(260,(L>3000?2100:1500),ad):1; if(z>L&&z<L+900)at=at+(1-at)*ss(L,L+900,z); m=m+(yy-m)*at;} }
  if(G){ float gx=(G==1? -1500-500*sinf(z/2600): 1450+380*sinf(z/1900)) ,gd=fabsf(x-gx)/ (G==1?430:360); if(gd<3.2f&&z<L+900){float gy=P[j]*.75f+(G==1?-330:-60)-40; float w=(1-ss(.75f,3.1f,gd))*(1-ss(L+200,L+880,z)); m=m*(1-w)+(gy+10*cosf(gd*2))*w; gl[j*N+i]=(1-ss(.8f,1.05f,gd))*(1-ss(L+300,L+900,z));}}
  float w=1-ss(70,260,ad); if(z>L+200)w*=1-ss(L+200,L+700,z); if(z<-200)w*=ss(-900,-200,z); m=m*(1-w)+P[j]*w; corr[j*N+i]=w; h[j*N+i]=m; }
 /* droplet erosion */
 srand(sd); for(int it=0;it<420000*(N/1024)*(N/1024);it++){float x=rand()/(float)RAND_MAX*(N-3)+1,y=rand()/(float)RAND_MAX*(N-3)+1,dx=0,dy=0,sp=1,w=1,s=0;
  for(int q=0;q<48;q++){int i=x,j=y;float u=x-i,f=y-j;float*a=h+j*N+i;float g00=a[0],g10=a[1],g01=a[N],g11=a[N+1];float gx=(g10-g00)*(1-f)+(g11-g01)*f,gy=(g01-g00)*(1-u)+(g11-g10)*u;float H0=g00*(1-u)*(1-f)+g10*u*(1-f)+g01*(1-u)*f+g11*u*f;
   dx=dx*.1f-gx*.9f;dy=dy*.1f-gy*.9f;float l=sqrtf(dx*dx+dy*dy);if(l<1e-6)break;dx/=l;dy/=l;float nx=x+dx,ny=y+dy;if(nx<1||ny<1||nx>=N-2||ny>=N-2)break;int i2=nx,j2=ny;float u2=nx-i2,f2=ny-j2;float*b=h+j2*N+i2;float H1=b[0]*(1-u2)*(1-f2)+b[1]*u2*(1-f2)+b[N]*(1-u2)*f2+b[N+1]*u2*f2;float dh=H1-H0;
   float cap=fmaxf(-dh,.05f)*sp*w*.9f;float am; if(s>cap||dh>0){am=dh>0?fminf(dh,s):(s-cap)*.3f;s-=am;}else{am=-fminf((cap-s)*.22f,-dh*.6f);s-=am;}
   am*=1-corr[j*N+i]; a[0]+=am*(1-u)*(1-f);a[1]+=am*u*(1-f);a[N]+=am*(1-u)*f;a[N+1]+=am*u*f; sp=sqrtf(fmaxf(.01f,sp*sp-dh*.12f));if(sp>6)sp=6;w*=.97f;x=nx;y=ny;}}
 FILE*f=fopen(v[k],"wb");fwrite(h,4,N*N,f);fwrite(gl,4,N*N,f);fclose(f);return 0;}
