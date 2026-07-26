%{
#include <iostream>
#include <fstream>
#include <stack>

using namespace std;

stack<char> bracket_stack;
bool is_matched=true;

ofstream logout;
void check_closing(char closing_char, char expected_opening){
    if(!is_matched) return;
    if(bracket_stack.empty() || bracket_stack.top()!+expected_opening) is_matched=false;
    else bracket_stack.pop();
}
%}

%option noyywrap

%%
"(" { if (is_matched) bracket_stack.push('('); }
"{" { if (is_matched) bracket_stack.push('{'); }
"[" { if (is_matched) bracket_stack.push('['); }

")" { check_closing(')', '('); }
"}" { check_closing('}', '{'); }
"]" { check_closing(']', '['); }

[ \t\r\n] ;
. ;
%%

int main(int argc, char* argv[]){
    if(argc>1){
        FILE *fin=fopen(argv[1], "r");
        if(fin) yyin=fin;
    }
    logout.open("log.txt");
    yylex();
    if(!is_matched || !bracket_stack.empty()) logout << "unmatched brackets." <<endl;
    else logout<<"brackets are matched."<<endl;
    logout.close();
    return 0;
}