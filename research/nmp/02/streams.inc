// Included within Ramulator LoadStoreTrace, after the read drain patch.
// Arrays retain history for verification. Occupancy is bounded by credits.
struct Line {
  long long addr;
  int tile;
  bool end, ready=false;
  long when=0;
};
struct Slice {
  std::vector<Line> v;
  size_t sent=0, pushed=0, used=0;
  long pe=0, drain=0;
  size_t peak=0;
};
Slice s[5];
bool streams=false;
long now=0, wire=0, reduce[2]={0,0}, last[2]={0,0}, returned[2]={0,0};
long refused=0, no_credit=0, drain_wait=0, link_wait=0, groups=0;
int src=-1, rr=0, tx=0, L=0, depth=4, pace=64, fifo=4;
size_t total=0, used=0;
void load_streams(){
  streams=true;
  L=std::stoi(getenv("BS_L"));
  depth=std::stoi(getenv("BS_D"));
  std::ifstream f(m_trace_path);
  int tile,k,end;
  long long a;
  auto add=[&](int j){
    if (a%256 || a<0 || tile<0 || tile>1 || j<0 || j>4) throw std::runtime_error("bad burst");
    for (int w=0;w<4;++w) s[j].v.push_back({a+w*64,tile,bool(end && w==3)});
  };
  while (f>>tile>>k>>end>>a){ add(k); total+=4; }
  if (!f.eof() || !total || depth<1 || L<0) throw std::runtime_error("bad workload");
  if (getenv("BS_BG")){
    std::ifstream b(getenv("BS_BG"));
    tile=end=0;
    while (b>>a) add(4);
    if (s[4].v.size()!=2048) throw std::runtime_error("bad interferer");
  }
}
void cycle_streams(){
  // At time now, all callbacks through controller tick now are visible.
  if (now>2000000) throw std::runtime_error("timeout");
  for (int k=0;k<4;k++){
    auto& h=s[k];
    if (h.used>=h.pushed || h.pe>now || h.v[h.used].when>now) continue;
    auto& x=h.v[h.used];
    // Two group banks. Drain can overlap the next group's accumulation.
    if (x.end && now+20<h.drain){ ++drain_wait; continue; }
    ++h.used; ++used;
    h.pe=now+20;
    if (x.end){
      ++groups;
      h.drain=h.pe+259*5;
      reduce[x.tile]=std::max(reduce[x.tile],h.drain);
    }
  }
  // One FIFO per slice. A bypass is local. Host routes tagged 64 B lines
  // over a single shared payload link. Credit is reserved at launch.
  const int first=tx;
  for (int j=0;j<4;j++){
    int k=(first+j)%4;
    auto& h=s[k];
    if (h.pushed>=h.sent || !h.v[h.pushed].ready || h.pushed-h.used>=size_t(fifo)) continue;
    if (L && wire>now){++link_wait; break;}
    h.v[h.pushed++].when=now+L;
    wire=now+L;
    tx=(k+1)%4;
    if (L) break;
  }
  // Round robin on 256 B burst boundaries. A released background burst has
  // priority at a boundary. Source remains locked through all four accepts.
  if (src<0){
    if (s[4].sent<s[4].v.size() && long(s[4].sent/4)*pace<=now) src=4;
    else {
      bool left=false;
      for(int j=0;j<4;j++){
        int k=(rr+j)%4;
        auto& h=s[k];
        if (h.sent>=h.v.size()) continue;
        left=true;
        if (h.sent/4-h.pushed/4<size_t(depth)){src=k;rr=(k+1)%4;break;}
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
    req.callback=[this,k=src,i=h.sent](Request&){
      auto& r=s[k].v.at(i);
      if (r.ready || !reads_pending) throw std::runtime_error("bad completion");
      r.ready=true;
      --reads_pending;
      ++returned[k==4]; last[k==4]=now;
    };
    if (m_memory_system->send(req)){
      ++reads_pending; ++h.sent;
      h.peak=std::max(h.peak,(h.sent+3)/4-h.pushed/4);
      if (src<4 && h.peak>size_t(depth)) throw std::runtime_error("credit overflow");
      if (h.sent%4==0) src=-1;
    } else ++refused;
  }
  ++now;
}
bool done_streams(){
  if (used!=total || reads_pending || s[4].sent!=s[4].v.size()) return false;
  long end=reduce[0]+260*5;
  if (reduce[1]) end=std::max(end,reduce[1])+260*5;
  if (now<=end) return false;
  std::cout<<"STREAM "<<now<<" "<<end<<" "<<returned[0]<<" "<<returned[1]<<" "<<used
           <<" "<<reads_pending<<" "<<groups<<" "<<last[0]<<" "<<last[1]<<" "<<no_credit
           <<" "<<refused<<" "<<drain_wait<<" "<<link_wait;
  for(int k=0;k<4;k++) std::cout<<" "<<s[k].peak<<" "<<s[k].pe;
  std::cout<<std::endl;
  return true;
}
