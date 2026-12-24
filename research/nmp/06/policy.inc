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
