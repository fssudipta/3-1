%{
#include <iostream>
#include <stack>
#include <string>

using namespace std;

stack<char> brace_stack;
bool has_error = false;

void report_error(const string& msg) {
    if (!has_error) {
        cout << "Error: " << msg << endl;
        has_error = true;
    }
}
%}

%option noyywrap

%x KEY_STATE
%x COLON_STATE
%x VALUE_STATE
%x AFTER_VAL_STATE

%%

    /* --- INITIAL STATE --- */
"{" {
    brace_stack.push('{');
    BEGIN(KEY_STATE);
}

<INITIAL>[ \t\r\n]+ ;
<INITIAL>. {
    report_error("unmatched " + string(1, yytext[0]));
    return 0;
}

    /* --- KEY STATE --- */
<KEY_STATE>[ \t\r\n]+ ;

<KEY_STATE>\"[^\"]*\" {
    BEGIN(COLON_STATE);
}

<KEY_STATE>[a-zA-Z0-9_]+ {
    report_error("must be a quoted string");
    return 0;
}

<KEY_STATE>"}" {
    // Empty object {} or trailing comma before }
    if (brace_stack.empty()) {
        report_error("unmatched }");
        return 0;
    }
    brace_stack.pop();
    BEGIN(AFTER_VAL_STATE);
}

<KEY_STATE>. {
    report_error("must be a quoted string");
    return 0;
}

    /* --- COLON STATE --- */
<COLON_STATE>[ \t\r\n]+ ;

<COLON_STATE>":" {
    BEGIN(VALUE_STATE);
}

<COLON_STATE>\" {
    report_error("Missing separator");
    return 0;
}

<COLON_STATE>[^\t\r\n :] {
    report_error("Missing separator");
    return 0;
}

    /* --- VALUE STATE --- */
<VALUE_STATE>[ \t\r\n]+ ;

    /* Quoted String Value */
<VALUE_STATE>\"[^\"]*\" {
    BEGIN(AFTER_VAL_STATE);
}

    /* Nested Object Value */
<VALUE_STATE>"{" {
    brace_stack.push('{');
    BEGIN(KEY_STATE);
}

    /* Unquoted primitive (e.g., age: 29) */
<VALUE_STATE>[0-9]+|[a-zA-Z_]+ {
    report_error("must be a quoted string");
    return 0;
}

<VALUE_STATE>. {
    report_error("must be a quoted string");
    return 0;
}

    /* --- AFTER VALUE STATE --- */
<AFTER_VAL_STATE>[ \t\r\n]+ ;

<AFTER_VAL_STATE>"," {
    BEGIN(KEY_STATE);
}

<AFTER_VAL_STATE>"}" {
    if (brace_stack.empty()) {
        report_error("unmatched }");
        return 0;
    }
    brace_stack.pop();
    if (brace_stack.empty()) {
        BEGIN(INITIAL);
    } else {
        BEGIN(AFTER_VAL_STATE);
    }
}

<AFTER_VAL_STATE>. {
    report_error("Missing separator");
    return 0;
}

    /* --- EOF HANDLING --- */
<<EOF>> {
    if (!has_error) {
        if (!brace_stack.empty()) {
            report_error("unmatched {");
        } else {
            cout << "Valid JSON Structure" << endl;
        }
    }
    return 0;
}

%%

int main(int argc, char* argv[]) {
    if (argc > 1) {
        FILE *fin = fopen(argv[1], "r");
        if (fin) {
            yyin = fin;
        }
    }

    yylex();
    return 0;
}