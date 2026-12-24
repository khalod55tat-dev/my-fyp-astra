from pathlib import Path
s=Path('../03/streams.inc').read_text()
def patch(a,b):
    global s
    assert s.count(a)==1
    s=s.replace(a,b)
patch('void load_streams(){',Path('policy.inc').read_text()+'''
void load_streams(){
  mode=std::stoi(getenv("BS_POLICY")); mapping=std::stoi(getenv("BS_MAP"));
  if(mode<0 || mode>3 || mapping<0 || mapping>2)throw std::runtime_error("config");''')
a=s.index('    else {\n      bool left=false;')
b=s.index('  if (src>=0)',a)
s=s[:a]+'''    else if(now<next_choice) ++bubbles;
    else arbitrate();
  }
'''+s[b:]
patch('i=h.sent](Request&){','''i=h.sent](Request& done){
      const auto& v=done.addr_vec;
      if(v.size()!=6 || locate(done.addr)!=((v[4]<<4)|(v[3]<<2)|v[2]) ||
          done.addr!=s[k].v.at(i).addr)throw std::runtime_error("decoded address");
      ++mapped;
      if(k==4)bg_max=std::max(bg_max,now-long(i/4)*pace);
      else fg_max=std::max(fg_max,now-s[k].v.at(i).when);''')
patch('if (h.sent%4==0) src=-1;', '''if(h.sent%4==0){
        if(src<4){
          int a=locate(x.addr);
          predicted+=tag[a&15]==a+1;
          tag[a&15]=a+1;
          if(mode==3)next_choice=now+6;
        }
        src=-1;
      }''')
patch('<<bg_latency<<std::endl;', '''<<bg_latency<<" "<<choices<<" "<<deviated<<" "<<forced
      <<" "<<max_age<<" "<<bubbles<<" "<<mapped<<" "<<predicted<<" "<<fg_max<<" "<<bg_max<<std::endl;''')
Path('streams.inc').write_text(s)
