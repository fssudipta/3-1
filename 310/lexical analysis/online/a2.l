%{
#include <iostream>
#include <string>
#include <stack>

using namespace std;

stack<string> tag_stack;
%}

%option noyywrap

%%
"</book>" {
    if(tag_stack.empty() || tag_stack.top() != "<book>"){
        cout << "Invalid XML: tag mismatch </book>" <<endl;
        return 0;
    }
    tag_stack.pop();
}

"</title>" {
    if(tag_stack.empty() || tag_stack.top() != "<title>"){
        cout << "Invalid XML: tag mismatch </title>" <<endl;
        return 0;
    }
    tag_stack.pop();
}

"</author>" {
    if (tag_stack.empty() || tag_stack.top() != "<author>") {
        cout << "Invalid XML: tag mismatch </author>" << endl;
        return 0;
    }
    tag_stack.pop();
}

"<book>" {tag_stack.push("<book>");}
"<title>" {tag_stack.push("<title>");}
"<author>" {tag_stack.push("<author>");}

"</"[a-zA-Z0-9_]+">" {
    cout<<"Invalid XML: unsupported tag" <<yytext << endl;
    return 0;
}

"<"[a-zA-Z0-9_]+">" {
    cout<<"Invalid XML: unsupported tag" <<yytext << endl;
    return 0;
}

.|\n;

%%

int main(){
    if(argc>1) {
        FILE *fin = fopen(argv[1], "r");
        if(fin) yyin = fin;
    }
    yylex();
    if(!tag_stack.empty()){
        cout << "Invalid XML: missing closing tag for "<<tag_stack.top()<<endl;
    }
    else{
        cout << "Valid XML structure" <<endl;
    }
    return 0;
}