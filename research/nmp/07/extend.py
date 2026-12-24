from pathlib import Path
s=Path('../04/streams.inc').read_text()
def patch(a,b):
    global s
    assert s.count(a)==1
    s=s.replace(a,b)
patch('void load_streams(){','''int layout=0,mapping=0;
long long offset=0;
long checked=0,split=0,bank_mask=0, moves=0,prev_page[4]={-1,-1,-1,-1};
long long phys(long long a){
  long long z=a+offset;
  if(z<0 || z>=(1LL<<30)) throw std::runtime_error("foreground bounds");
  if(!layout)return z;
  long long col=z&8191, row=z>>17, b=(z>>13)&15;
  if(layout==2)b^=row&15;
  if(layout==3)b^=((row*13+7)&15); // optional diagnostic
  if(layout==4){ // blind, odd affine permutation within 1 GiB, in 8 KiB units
    return ((((z>>13)*40503+37)&131071)<<13)|col;
  }
  return ((b&3)<<30)|((b>>2)<<28)|(row<<13)|col;
}
void load_streams(){
  layout=std::stoi(getenv("BS_LAYOUT")); mapping=std::stoi(getenv("BS_M"));
  offset=std::stoll(getenv("BS_OFF"));''')
patch('while (f>>tile>>k>>end>>a){ add(k);','''while (f>>tile>>k>>end>>a){
    if(k<0 || k>=4 || a%256)throw std::runtime_error("bad trace");
    long long z=phys(a);
    if(phys(a+255)!=z+255)throw std::runtime_error("split");
    if(prev_page[k]!=(a+offset)/8192)++moves;
    prev_page[k]=(a+offset)/8192;
    a=z; add(k);''')
patch('while (b>>a) add(4);','''while (b>>a) {
      if(a<1LL<<30 || !(a&(3LL<<26)) || a>=1LL<<32)throw std::runtime_error("overlap");
      add(4);
    }''')
patch('s[4].v.size()!=3145728','s[4].v.size()!=(nt==149?2097152:65536)')
patch('i=h.sent](Request&){','''i=h.sent](Request& done){
      const auto &v=done.addr_vec;
      long long a=done.addr;
      if(v.size()!=6 || a!=s[k].v.at(i).addr)throw std::runtime_error("address");
      int b=v[2]+4*v[3],row=v[4],co=v[5];
      long long check=0;
      if(mapping==0) check=(long long(row)<<17)|(b<<13)|(co<<6);
      if(mapping==1) check=(long long(v[2])<<30)|(long long(v[3])<<28)|(row<<13)|(co<<6);
      if(mapping==2) check=(long long(row^(co>>4))<<17)|((co&124)<<10)|(((b^co)&15)<<8)|((co&3)<<6);
      if(check!=a)throw std::runtime_error("map mismatch");
      if(k<4)bank_mask|=1L<<b;
      ++checked;'''.replace('long long(','static_cast<long long>('))
patch('<<bg_latency<<std::endl;', '<<bg_latency<<" "<<checked<<" "<<bank_mask<<" "<<moves<<std::endl;')
Path('streams.inc').write_text(s)
