%{
#include <iostream>
#include <stack>
#include <string>

using namespace std;

stack<char> brace_stack;
bool error=false;

void report_error(const string& msg){
    if(!error) {
        cout<<"error: "<<msg<<endl;
        error=true;
    }
}
%}

%option noyywrap

%x KEY_STATE
%x COLON_STATE
%x VALUE_STATE
%x AFTER_VAL_STATE

%%

"{" {
    brace_stack.push('{');
    BEGIN(KEY_STATE);
}

<INITIAL>[ \t\r\n]+ ;
<INITIAL>. {
    report_error("unmatched " + string(1, yytext[0]));
    return 0;
}
<KEY_STATE>[ \t\r\n]+ ;
<KEY_STATE>\"[^\"]*\" {
    BEGIN(COLON_STATE);
}

<KEY_STATE>[a-zA-Z0-9_]+ {
    report_error("must be a quoted string");
    return 0;
}

<KEY_STATE>"}" {
    if(brace_stack.empty()){
        report_error("unmatched }");
        return 0;
    }
    brace_stack.pop();
    BEGIN(AFTER_VAL_STATE);
}

<KEY_STATE>. {
    report_error("must be quoted string");
    return 0;
}

<COLON_STATE>[ \t\r\n]+ ;
<COLON_STATE>":" {
    BEGIN(VALUE_STATE);
}
<COLON_STATE>\" {
    report_error("missing seperator");
    return 0;
}

<COLON_STATE>[^\t\r\n :] {
    report_error("missing seperator");
    return 0;
}

<VALUE_STATE>[ \t\r\n]+ ;
<VALUE_STATE>\"[^\"]*\" {
    BEGIN(AFTER_VAL_STATE);
}

<VALUE_STATE>