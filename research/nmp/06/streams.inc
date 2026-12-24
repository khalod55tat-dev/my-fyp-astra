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
// Software admission policy. Only foreground accepts update the predictor.
int mode=0, mapping=0, age[4]={}, tag[16]={};
long choices=0, deviated=0, forced=0, max_age=0, bubbles=0, mapped=0, predicted=0;
long next_choice=0, bg_max=0, fg_max=0;
int locate(long long a) const {
  int bank=0,row=0;
  if(mapping==0){ bank=(a>>13)&15; row=a>>17; }
  if(mapping==1){
    int t=a>>28; bank=((t&3)<<2)|(t>>2); row=(a>>13)&32767;
  }
  if(mapping==2){
    int col=((a>>6)&3)|((a>>10)&124);
    bank=((a>>8)^col)&15; row=(a>>17)^(col>>4);
  }
  return (row<<4)|bank; // low two bits are bankgroup
}
void arbitrate(){
  int first=-1, best=999, eligible=0;
  bool left=false;
  for(int j=0;j<4;j++){
    int k=(rr+j)%4;
    auto& h=s[k];
    if(h.sent==h.v.size()) continue;
    left=true;
    int queued=int(h.sent/4-h.pushed/4);
    if(queued>=depth) continue;
    eligible|=1<<k;
    if(first<0)first=k;
    int a=locate(h.v[h.sent].addr+(mapping==2 && !getenv("BS_FIRST")?192:0));
    int penalty=(tag[a&15]==a+1)?0:(tag[a&15]?2:1);
    // Optimistic cover counts reserved bursts, not ready FIFO lines.
    // Keep a strict refill priority when no full burst is outstanding.
    int score=mode?queued*2:0;
    if(mode>=2 && queued>0) score+=penalty*2;
    if(mode && age[k]>=7) score=-age[k];
    if(score<best){src=k;best=score;}
  }
  if(src<0){if(left)++no_credit;return;}
  ++choices; deviated+=src!=first;
  if(age[src]>=7)++forced;
  for(int j=0;j<4;j++){
    if(j==src || !(eligible&(1<<j))) age[j]=0;
    else ++age[j];
    max_age=std::max(max_age,long(age[j]));
    if(age[j]>10)throw std::runtime_error("age guard");
  }
  rr=(src+1)%4;
}

void load_streams(){
  mode=std::stoi(getenv("BS_POLICY")); mapping=std::stoi(getenv("BS_MAP"));
  if(mode<0 || mode>3 || mapping<0 || mapping>2)throw std::runtime_error("config");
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
    for (int w=0;w<4;++w) s[j].v.push_back({a+w*64,tile,bool(end && w==3)});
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
    if (L && wire>now){++link_wait; break;}
    h.v[h.pushed++].when=now+L;
    wire=now+L;
    tx=(k+1)%4;
    if (L) break;
  }
  // Round robin on 256 B burst boundaries. A released background burst has
  // priority at a boundary. Source remains locked through all four accepts.
  if (src<0){
    if (4*background_due()>int(s[4].v.size())) throw std::runtime_error("background exhausted");
    if (int(s[4].sent)<4*background_due()) src=4;
    else if(now<next_choice) ++bubbles;
    else arbitrate();
  }
  if (src>=0){
    auto& h=s[src];
    auto& x=h.v[h.sent];
    Request req(x.addr,Request::Type::Read);
    req.size_bytes=m_memory_system->get_tx_bytes();
    if(req.size_bytes!=64 || x.addr%64) throw std::runtime_error("bad transaction size");
    req.callback=[this,k=src,i=h.sent](Request& done){
      const auto& v=done.addr_vec;
      if(v.size()!=6 || locate(done.addr)!=((v[4]<<4)|(v[3]<<2)|v[2]) ||
          done.addr!=s[k].v.at(i).addr)throw std::runtime_error("decoded address");
      ++mapped;
      if(k==4)bg_max=std::max(bg_max,now-long(i/4)*pace);
      else fg_max=std::max(fg_max,now-s[k].v.at(i).when);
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
      if(h.sent%4==0){
        if(src<4){
          int a=locate(x.addr);
          predicted+=tag[a&15]==a+1;
          tag[a&15]=a+1;
          if(mode==3)next_choice=now+6;
        }
        src=-1;
      }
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
  std::cout<<" "<<parity_wait<<" "<<fg_latency<<" "<<bg_latency<<" "<<choices<<" "<<deviated<<" "<<forced
      <<" "<<max_age<<" "<<bubbles<<" "<<mapped<<" "<<predicted<<" "<<fg_max<<" "<<bg_max<<std::endl;
  return true;
}
