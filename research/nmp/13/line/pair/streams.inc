// Included within Ramulator LoadStoreTrace, after the read drain patch.
// Arrays retain history for verification. Occupancy is bounded by credits.
struct Line {
  long long addr;
  int tile;
  bool end, ready=false;
  long when=0;
};
struct Slice {
  size_t arriving=0, delivered=0;
  long ready_at=0;
  long free_slot[2]={}, bank_free[2]={}, next_pair=0;
  int tile=-1, hdr=0, sc=16, part=0, next=0, bank=0;

  std::vector<Line> v;
  size_t sent=0, pushed=0, used=0;
  long pe=0, drain=0;
  size_t peak=0;
};
Slice s[5];
bool streams=false;
int bridge=0, booked=0, high=0, limit=0;
long credits_out=0, credits_back=0, port_busy=0;
int slots=0, period=0, tail=0;
long pair_wait=0, bank_wait=0, pairs=0, scales=0, headers=0, busy=0;
long now=0, wire=0, reduce[149]={}, last[2]={0,0}, returned[2]={0,0};
long refused=0, no_credit=0, drain_wait=0, link_wait=0, groups=0;
int src=-1, rr=0, tx=0, L=0, depth=4, pace=64, fifo=4;
size_t total=0, used=0, left[149]={};
int next_tile=0;
int nt=0, quantum=1, streak=0, prev=-1;
long finish[149]={}, end_tick=0, parity_wait=0, fg_latency=0, bg_latency=0;
int budget=0,quota=0,cut=0,live=0,peak=0,watch=0,oldest=0;
long throttled=0,urgent=0,latest=0;
bool alone=false;
std::vector<long> delays;
int background_due(){
  if(s[4].v.empty()) return 0;
  if(quota) return std::min(quota,int(now/pace+1));
  long horizon=end_tick ? std::min(now,end_tick-1) : now;
  return int(horizon/pace+1);
}
int layout=0,mapping=0;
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
  offset=std::stoll(getenv("BS_OFF"));
  streams=true;
  bridge=std::stoi(getenv("BRIDGE"));
  limit=std::stoi(getenv("SLOTS13"));
  slots=std::stoi(getenv("STAGES"));
  period=std::stoi(getenv("PERIOD"));
  tail=std::stoi(getenv("TAIL"));
  if(slots<1 || slots>2 || period<32 || tail<0)throw std::runtime_error("setup");
  budget=std::stoi(getenv("BS_LIMIT")); // accepted foreground lines awaiting a callback
  quota=std::stoi(getenv("BS_COUNT"));
  cut=std::stoi(getenv("BS_CUT"));
  pace=std::stoi(getenv("BS_PACE"));
  alone=std::stoi(getenv("BS_ALONE"));
  if(alone && !quota)throw std::runtime_error("unbounded solo");
  quantum=std::stoi(getenv("BS_Q"));
  if(quantum<1) throw std::runtime_error("bad quantum");
  L=std::stoi(getenv("BS_L"));
  depth=std::stoi(getenv("BS_D"));
  std::ifstream f(m_trace_path);
  int tile,k,end;
  long long a;
  auto add=[&](int j){
    if (a%256 || a<0 || tile<0 || tile>148 || j<0 || j>4) throw std::runtime_error("bad burst");
    for (int w=0;w<4;++w) s[j].v.push_back({a+w*64,tile,bool(end && w==3)});
  };
  while (f>>tile>>k>>end>>a){
    if(k<0 || k>=4 || a%256)throw std::runtime_error("bad trace");
    long long z=phys(a);
    if(phys(a+255)!=z+255)throw std::runtime_error("split");
    if(prev_page[k]!=(a+offset)/8192)++moves;
    prev_page[k]=(a+offset)/8192;
    a=z; add(k); total+=4; ++left[tile]; nt=std::max(nt,tile+1); }
  if (!f.eof() || !total || depth<1 || L<0) throw std::runtime_error("bad workload");
  if (getenv("BS_BG")){
    std::ifstream b(getenv("BS_BG"));
    tile=end=0;
    while (b>>a) {
      if((layout!=2 && a<1LL<<30) || !(a&(3LL<<26)) || a>=1LL<<32)throw std::runtime_error("overlap");
      add(4);
    }
    delays.resize(s[4].v.size()/4);
    if (s[4].v.size()!=(nt==149?2097152:65536)) throw std::runtime_error("bad interferer");
  }
}
void cycle_streams(){
  // At time now, all callbacks through controller tick now are visible.
  if (now>60000000) throw std::runtime_error("timeout");
  for (int k=0;k<4;k++){
    auto& h=s[k];
    if (h.used>=h.pushed || h.pe>now || h.v[h.used].when>now) continue;
    auto& x=h.v[h.used];
    if(x.tile>=2 && (!finish[x.tile-2] || now<finish[x.tile-2])){
       ++parity_wait; continue;
    }
    // All slice actions launch only on 240 MHz edges. Other time is DDR ticks.
    if(now%5)continue;
    if(x.tile!=h.tile){
      if(h.part || h.sc!=16 || h.hdr)throw std::runtime_error("incomplete group");
      h.tile=x.tile; h.hdr=(nt==149?8:0);
    }
    if(h.hdr){--h.hdr; ++headers;}
    else if(h.sc){
      if(now<h.bank_free[h.bank]){bank_wait+=5;continue;}
      --h.sc; ++scales;
    } else {
      if(now<h.free_slot[h.next]){pair_wait+=5;continue;}
      if(++h.part==8){
        long launch=std::max(now+20,h.next_pair);
        busy+=launch-(now+20);
        h.free_slot[h.next]=launch+32*5;
        h.next_pair=launch+period*5;
        h.next=(h.next+1)%slots; h.part=0; ++pairs;
        if(x.end){
          long start=launch+(32+tail)*5;
          if(start<h.drain)drain_wait+=h.drain-start;
          h.drain=std::max(start,h.drain)+259*5;
          h.bank_free[h.bank]=h.drain;
          h.bank^=1; h.sc=16; ++groups;
          reduce[x.tile]=std::max(reduce[x.tile],h.drain);
        }
      } else if(x.end)throw std::runtime_error("split plane pair");
    }
    ++h.used; ++used;
    if(h.used%4==0) --left[x.tile];
    h.pe=now+20;
  }
  // Each tile finishes once all its groups have launched their drains.
  // left counts bursts, decremented on each fourth line below.
  for(;next_tile<nt;next_tile++) {
    int t=next_tile;
    if(left[t]) break;
    if(!finish[t]) finish[t]=std::max(reduce[t], t?finish[t-1]:0L)+260*5;
  }
  end_tick=finish[nt-1];
  // One FIFO per slice. A bypass is local. Host routes tagged 64 B lines
  // over a single shared payload link. Credit is reserved at launch.
  // Address-side credit is released on final ordered beat in the endpoint.
  // One 64-byte line may be in transit per slice. Reservation owned from first accept.
  // Receive into the original 8 burst slots. Forward only fully received lines.
  if(bridge && now%5==0){
    for(int k=0;k<4;k++){
      auto& h=s[k];
      if(h.arriving>h.delivered && now>=h.ready_at){
        if(++h.delivered%4==0){
          if(--booked<0)throw std::runtime_error("underflow 13");
          ++credits_back;
        }
      }
      if(h.arriving==h.delivered && h.arriving<h.sent && h.v[h.arriving].ready){
        ++h.arriving;h.ready_at=now+20;
      }
      if(h.arriving>h.delivered)port_busy+=5;
    }
  }
  const int first=tx;
  for (int j=0;j<4;j++){
    int k=(first+j)%4;
    auto& h=s[k];
    if ((bridge && h.pushed>=h.delivered) || h.pushed>=h.sent || !h.v[h.pushed].ready || h.pushed-h.used>=size_t(fifo)) continue;
    if (L && wire>now){++link_wait; break;}
    h.v[h.pushed++].when=now+L;
    wire=now+L;
    tx=(k+1)%4;
    if (L) break;
  }
  // Conservative monitor of the oldest scheduled, incomplete burst.
  // No change to an already selected 256 B source.
  int due=background_due();
  while(oldest<due && s[4].v[4*oldest].ready && s[4].v[4*oldest+1].ready &&
        s[4].v[4*oldest+2].ready && s[4].v[4*oldest+3].ready)++oldest;
  watch=std::max(watch,due-oldest);
  bool slow=cut && oldest<due && now-long(oldest)*pace>=std::abs(cut);
  int bound=slow?(cut<0?4:8):budget;
  if(slow)++urgent;
  // Round robin on 256 B burst boundaries. A released background burst has
  // priority at a boundary. Source remains locked through all four accepts.
  if (src<0){
    if (4*background_due()>int(s[4].v.size())) throw std::runtime_error("background exhausted");
    if (int(s[4].sent)<4*background_due()) src=4;
    else if(alone) {}
    else if((bridge && booked>=limit) || (bound && live+4>bound)) ++throttled;
    else {
      bool left=false;
      for(int j=0;j<4;j++){
        int k=(rr+j)%4;
        auto& h=s[k];
        if (h.sent>=h.v.size()) continue;
        left=true;
        if (h.sent/4-h.pushed/4<size_t(depth)){src=k;
          streak=(prev==k ? streak+1:1); prev=k;
          if(streak>=quantum){ rr=(k+1)%4; streak=0; } else rr=k;
          break;}
      }
      if (left && src<0) ++no_credit;
    }
  }
  if (src>=0){
    auto& h=s[src];
    auto& x=h.v[h.sent];
    Request req(x.addr,Request::Type::Read);
    req.size_bytes=m_memory_system->get_tx_bytes();
    if(req.size_bytes!=64 || x.addr%64) throw std::runtime_error("bad transaction size");
    req.callback=[this,k=src,i=h.sent](Request& done){
      const auto &v=done.addr_vec;
      long long a=done.addr;
      if(v.size()!=6 || a!=s[k].v.at(i).addr)throw std::runtime_error("address");
      int b=v[2]+4*v[3],row=v[4],co=v[5];
      long long check=0;
      if(mapping==0) check=(static_cast<long long>(row)<<17)|(b<<13)|(co<<6);
      if(mapping==1) check=(static_cast<long long>(v[2])<<30)|(static_cast<long long>(v[3])<<28)|(row<<13)|(co<<6);
      if(mapping==2) check=(static_cast<long long>(row^(co>>4))<<17)|((co&124)<<10)|(((b^co)&15)<<8)|((co&3)<<6);
      if(check!=a)throw std::runtime_error("map mismatch");
      if(k<4)bank_mask|=1L<<b;
      ++checked;
      auto& r=s[k].v.at(i);
      if (r.ready || !reads_pending) throw std::runtime_error("bad completion");
      r.ready=true;
      if(k==4){
        long delay=now-long(i/4)*pace;
        if(delay<=0) throw std::runtime_error("causality");
        bg_latency+=delay;
        delays.at(i/4)=std::max(delay,delays[i/4]);
      } else {
        fg_latency+=now-r.when;
        if(--live<0)throw std::runtime_error("underflow");
      }
      --reads_pending;
      ++returned[k==4]; last[k==4]=now;
    };
    if (m_memory_system->send(req)){
      if(src<4){
        if(bridge && h.sent%4==0){
          high=std::max(high,++booked);++credits_out;
          if(booked>limit)throw std::runtime_error("overflow 13");
        }
        peak=std::max(peak,++live);
        if(budget && live>budget)throw std::runtime_error("overflow");
      }
      x.when=now; ++reads_pending; ++h.sent;
      h.peak=std::max(h.peak,(h.sent+3)/4-h.pushed/4);
      if (src<4 && h.peak>size_t(depth)) throw std::runtime_error("credit overflow");
      if (h.sent%4==0) src=-1;
    } else ++refused;
  }
  ++now;
}
bool done_streams(){
  long end=end_tick;
  if(!alone && (!end || now<=end || used!=total))return false;
  int cnt=quota?quota:background_due();
  if(reads_pending || int(s[4].sent)!=4*cnt)return false;
  if(live || returned[1]!=4*cnt) throw std::runtime_error("drain");
  if(bridge && (booked || credits_out!=credits_back || credits_back*4!=long(total) ||
         port_busy!=long(total)*20))throw std::runtime_error("bridge drain");
  std::cout<<"BRIDGE "<<high<<" "<<credits_back<<" "<<port_busy<<std::endl;
  delays.resize(cnt);
  long sum=0,late=0;
  for(auto d:delays){if(d<=0)throw std::runtime_error("missing");sum+=d; late+=d>256;}
  std::sort(delays.begin(),delays.end());
  auto q=[&](int p){return cnt?delays[(long(cnt)*p+99)/100-1]:0L;};
  if(scales!=16*groups || headers!=(nt==149?149*32:0) || pairs*8+scales+headers!=used)
    throw std::runtime_error("pair coverage");
  for(int k=0;k<4;++k)
    if(s[k].part || s[k].sc!=16 || s[k].hdr || s[k].drain>end)throw std::runtime_error("unfinished");
  std::cout<<"PAIRS "<<pairs<<" "<<scales<<" "<<headers<<" "<<pair_wait<<" "<<bank_wait<<" "<<busy<<std::endl;
  std::cout<<"QOS "<<cnt<<" "<<sum<<" "<<q(50)<<" "<<q(95)<<" "<<q(99)<<" "<<q(100)
           <<" "<<late<<" "<<peak<<" "<<watch<<" "<<throttled<<" "<<urgent<<std::endl;
  std::cout<<"STREAM "<<now<<" "<<end<<" "<<returned[0]<<" "<<returned[1]<<" "<<used
           <<" "<<reads_pending<<" "<<groups<<" "<<last[0]<<" "<<last[1]<<" "<<no_credit
           <<" "<<refused<<" "<<drain_wait<<" "<<link_wait;
  for(int k=0;k<4;k++) std::cout<<" "<<s[k].peak<<" "<<s[k].pe;
  std::cout<<" "<<parity_wait<<" "<<fg_latency<<" "<<bg_latency<<" "<<checked<<" "<<bank_mask<<" "<<moves<<std::endl;
  std::cout<<"TILES";
  for(int t=0;t<nt;t++) std::cout<<" "<<finish[t];
  std::cout<<std::endl;
  return true;
}
