from pathlib import Path
s=Path('../07/streams.inc').read_text()
def patch(a,b):
    global s
    assert s.count(a)==1
    s=s.replace(a,b)
patch('int background_due(){','''int budget=0,quota=0,cut=0,live=0,peak=0,watch=0,oldest=0;
long throttled=0,urgent=0,latest=0;
bool alone=false;
std::vector<long> delays;
int background_due(){''')
patch('  long horizon=', '''  if(quota) return std::min(quota,int(now/pace+1));
  long horizon=''')
patch('  streams=true;', '''  streams=true;
  budget=std::stoi(getenv("BS_LIMIT")); // accepted foreground lines awaiting a callback
  quota=std::stoi(getenv("BS_COUNT"));
  cut=std::stoi(getenv("BS_CUT"));
  pace=std::stoi(getenv("BS_PACE"));
  alone=std::stoi(getenv("BS_ALONE"));
  if(alone && !quota)throw std::runtime_error("unbounded solo");''')
patch('if(a<1LL<<30 || !(a&(3LL<<26))','if((layout!=2 && a<1LL<<30) || !(a&(3LL<<26))')
patch('    if (s[4].v.size()!=','    delays.resize(s[4].v.size()/4);\n    if (s[4].v.size()!=')
patch('  // Round robin on', '''  // Conservative monitor of the oldest scheduled, incomplete burst.
  // No change to an already selected 256 B source.
  int due=background_due();
  while(oldest<due && s[4].v[4*oldest].ready && s[4].v[4*oldest+1].ready &&
        s[4].v[4*oldest+2].ready && s[4].v[4*oldest+3].ready)++oldest;
  watch=std::max(watch,due-oldest);
  bool slow=cut && oldest<due && now-long(oldest)*pace>=std::abs(cut);
  int bound=slow?(cut<0?4:8):budget;
  if(slow)++urgent;
  // Round robin on''')
patch('    else {\n      bool left=false;', '''    else if(alone) {}
    else if(bound && live+4>bound) ++throttled;
    else {
      bool left=false;''')
patch('      if(k==4) bg_latency+=now-long(i/4)*pace;\n      else fg_latency+=now-r.when;', '''      if(k==4){
        long delay=now-long(i/4)*pace;
        if(delay<=0) throw std::runtime_error("causality");
        bg_latency+=delay;
        delays.at(i/4)=std::max(delay,delays[i/4]);
      } else {
        fg_latency+=now-r.when;
        if(--live<0)throw std::runtime_error("underflow");
      }''')
patch('      x.when=now; ++reads_pending;', '''      if(src<4){
        peak=std::max(peak,++live);
        if(budget && live>budget)throw std::runtime_error("overflow");
      }
      x.when=now; ++reads_pending;''')
patch('  if (!end || now<=end || used!=total || reads_pending || int(s[4].sent)!=4*background_due()) return false;', '''  if(!alone && (!end || now<=end || used!=total))return false;
  int cnt=quota?quota:background_due();
  if(reads_pending || int(s[4].sent)!=4*cnt)return false;
  if(live || returned[1]!=4*cnt) throw std::runtime_error("drain");
  delays.resize(cnt);
  long sum=0,late=0;
  for(auto d:delays){if(d<=0)throw std::runtime_error("missing");sum+=d; late+=d>256;}
  std::sort(delays.begin(),delays.end());
  auto q=[&](int p){return cnt?delays[(long(cnt)*p+99)/100-1]:0L;};
  std::cout<<"QOS "<<cnt<<" "<<sum<<" "<<q(50)<<" "<<q(95)<<" "<<q(99)<<" "<<q(100)
           <<" "<<late<<" "<<peak<<" "<<watch<<" "<<throttled<<" "<<urgent<<std::endl;''')
Path('streams.inc').write_text(s)
