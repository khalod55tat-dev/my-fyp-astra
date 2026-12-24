// Included within Ramulator LoadStoreTrace, after the read drain patch.
// Arrays retain history for verification. Occupancy is bounded by credits.
struct Line {
  long long addr;
  int tile;
  bool end, ready=false;
  long when=0; bool local=false;
};
struct Slice {
  std::vector<Line> v;
  size_t sent=0, pushed=0, used=0;
  long pe=0, drain=0;
  size_t peak=0;
};
Slice s[5];
bool streams=false;
long port=0, hits=0, port_stalls=0;
long now=0, wire=0, reduce[6]={}, last[2]={0,0}, returned[2]={0,0};
long refused=0, no_credit=0, drain_wait=0, link_wait=0, groups=0;
int src=-1, rr=0, tx=0, L=0, depth=4, pace=64, fifo=4;
size_t total=0, used=0, left[6]={};
int nt=0, quantum=1, streak=0, prev=-1;
long finish[6]={}, end_tick=0, parity_wait=0, fg_latency=0, bg_latency=0;
int background_due(){
  if(s[4].v.empty()) return 0;
  long horizon=end_tick ? std::min(now,end_tick-1) : now;
  return int(horizon/pace+1);
}
void load_streams(){
  streams=true;
  quantum=std::stoi(getenv("BS_Q"));
  if(quantum<1) throw std::runtime_error("bad quantum");
  L=std::stoi(getenv("BS_L"));
  depth=std::stoi(getenv("BS_D"));
  std::ifstream f(m_trace_path);
  int tile,k,end;
  long long a;
  auto add=[&](int j){
    if (a%256 || a<0 || tile<0 || tile>5 || j<0 || j>4) throw std::runtime_error("bad burst");
    for (int w=0;w<4;++w) s[j].v.push_back({a+w*64,tile,bool((end&1) && w==3),false,0,bool(end&2)});
  };
  while (f>>tile>>k>>end>>a){ add(k); total+=4; ++left[tile]; nt=std::max(nt,tile+1); }
  if (!f.eof() || !total || depth<1 || L<0) throw std::runtime_error("bad workload");
  if (getenv("BS_BG")){
    std::ifstream b(getenv("BS_BG"));
    tile=end=0;
    while (b>>a) add(4);
    if (s[4].v.size()!=65536) throw std::runtime_error("bad interferer");
  }
}
void cycle_streams(){
  // At time now, all callbacks through controller tick now are visible.
  if (now>2000000) throw std::runtime_error("timeout");
  for (int k=0;k<4;k++){
    auto& h=s[k];
    if (h.used>=h.pushed || h.pe>now || h.v[h.used].when>now) continue;
    auto& x=h.v[h.used];
    if(x.tile>=2 && (!finish[x.tile-2] || now<finish[x.tile-2])){
       ++parity_wait; continue;
    }
    // Two group banks. Drain can overlap the next group's accumulation.
    if (x.end && now+20<h.drain){ ++drain_wait; continue; }
    ++h.used; ++used;
    if(h.used%4==0) --left[x.tile];
    h.pe=now+20;
    if (x.end){
      ++groups;
      h.drain=h.pe+259*5;
      reduce[x.tile]=std::max(reduce[x.tile],h.drain);
    }
  }
  // Each tile finishes once all its groups have launched their drains.
  // left counts bursts, decremented on each fourth line below.
  for(int t=0;t<nt;t++) {
    if(left[t]) break;
    if(!finish[t]) finish[t]=std::max(reduce[t], t?finish[t-1]:0L)+260*5;
  }
  end_tick=finish[nt-1];
  // One FIFO per slice. A bypass is local. Host routes tagged 64 B lines
  // over a single shared payload link. Credit is reserved at launch.
  const int first=tx;
  for (int j=0;j<4;j++){
    int k=(first+j)%4;
    auto& h=s[k];
    if (h.pushed>=h.sent || !h.v[h.pushed].ready || h.pushed-h.used>=size_t(fifo)) continue;
    if(h.v[h.pushed].local){
      if(now<port){++port_stalls; continue;}
      port=now+5;
      h.v[h.pushed++].when=port;
      tx=(k+1)%4;
      continue;
    }
    if (L && wire>now){++link_wait; continue;}
    h.v[h.pushed++].when=now+L;
    wire=now+L;
    tx=(k+1)%4;
    // Other slices may use the local port while the link is busy.
  }
  // Round robin on 256 B burst boundaries. A released background burst has
  // priority at a boundary. Source remains locked through all four accepts.
  if (src<0){
    if (4*background_due()>int(s[4].v.size())) throw std::runtime_error("background exhausted");
    if (int(s[4].sent)<4*background_due()) src=4;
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
    if(x.local){
      if(src==4 || x.addr%64 || x.ready) throw std::runtime_error("invalid local line");
      x.ready=true; ++hits; ++h.sent;
      h.peak=std::max(h.peak,(h.sent+3)/4-h.pushed/4);
      if(h.peak>size_t(depth)) throw std::runtime_error("credit overflow");
      if(h.sent%4==0) src=-1;
      ++now;
      return;
    }
    Request req(x.addr,Request::Type::Read);
    req.size_bytes=m_memory_system->get_tx_bytes();
    if(req.size_bytes!=64 || x.addr%64) throw std::runtime_error("bad transaction size");
    req.callback=[this,k=src,i=h.sent](Request&){
      auto& r=s[k].v.at(i);
      if (r.ready || !reads_pending) throw std::runtime_error("bad completion");
      r.ready=true;
      if(k==4) bg_latency+=now-long(i/4)*pace;
      else fg_latency+=now-r.when;
      --reads_pending;
      ++returned[k==4]; last[k==4]=now;
    };
    if (m_memory_system->send(req)){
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
  if (!end || now<=end || used!=total || reads_pending || int(s[4].sent)!=4*background_due()) return false;
  std::cout<<"STREAM "<<now<<" "<<end<<" "<<returned[0]<<" "<<returned[1]<<" "<<used
           <<" "<<reads_pending<<" "<<groups<<" "<<last[0]<<" "<<last[1]<<" "<<no_credit
           <<" "<<refused<<" "<<drain_wait<<" "<<link_wait;
  for(int k=0;k<4;k++) std::cout<<" "<<s[k].peak<<" "<<s[k].pe;
  std::cout<<" "<<parity_wait<<" "<<fg_latency<<" "<<bg_latency<<" "<<hits<<" "<<port_stalls<<std::endl;
  return true;
}
