#include "Vbs_validate.h"
#include <iostream>
int main(){
    Vbs_validate v;
    unsigned count[3]={},ref,n=0;
    while(std::cin>>v.desc[0]){
        for(int i=1;i<8;i++)std::cin>>v.desc[i];
        if(!(std::cin>>v.window_base>>v.window_bytes>>v.timeout_cycles>>ref) || ref>2)return 2;
        v.eval();
        if(v.failure!=ref){
            std::cerr<<"Mismatch at line "<<n+1<<" expected "<<ref<<" got "<<int(v.failure)<<"\n";
            return 1;
        }
        ++count[ref];++n;
    }
    if(n!=103680)return 3;
    std::cout<<"PASS "<<n<<" descriptors valid="<<count[0]<<" shape/fields="<<count[1]<<" range="<<count[2]<<"\n";
}
