// UTM zone 18N (GRS80) <-> geographic, Krueger series: sub-millimetre inside the zone. Scene <-> UTM is a pure offset.
export const E0=460000,N0=4496000;
const a=6378137,f=1/298.257222101,k0=.9996,n=f/(2-f),A=a/(1+n)*(1+n*n/4+n**4/64);
const al=[n/2-2/3*n*n+5/16*n**3,13/48*n*n-3/5*n**3,61/240*n**3],be=[n/2-2/3*n*n+37/96*n**3,n*n/48+n**3/15,17/480*n**3],de=[2*n-2/3*n*n-2*n**3,7/3*n*n-8/5*n**3,56/15*n**3];
const L0=-75*Math.PI/180,R=180/Math.PI;
export function utmToLL(E,N){const x=N/(k0*A),y=(E-5e5)/(k0*A);let X=x,Y=y;for(let j=1;j<4;j++){X-=be[j-1]*Math.sin(2*j*x)*Math.cosh(2*j*y);Y-=be[j-1]*Math.cos(2*j*x)*Math.sinh(2*j*y)}
 const c=Math.asin(Math.sin(X)/Math.cosh(Y));let p=c;for(let j=1;j<4;j++)p+=de[j-1]*Math.sin(2*j*c);return[p*R,(L0+Math.atan2(Math.sinh(Y),Math.cos(X)))*R]}
export function llToUtm(la,lo){const p=la/R,l=lo/R-L0,q=2*Math.sqrt(n)/(1+n),t=Math.sinh(Math.atanh(Math.sin(p))-q*Math.atanh(q*Math.sin(p)));const x=Math.atan2(t,Math.cos(l)),y=Math.atanh(Math.sin(l)/Math.sqrt(1+t*t));let X=x,Y=y;for(let j=1;j<4;j++){X+=al[j-1]*Math.sin(2*j*x)*Math.cosh(2*j*y);Y+=al[j-1]*Math.cos(2*j*x)*Math.sinh(2*j*y)}return[5e5+k0*A*Y,k0*A*X]}
export const toScene=(E,N,h=0)=>[E-E0,h,-(N-N0)];
export const toUtm=(x,z)=>[x+E0,N0-z];
