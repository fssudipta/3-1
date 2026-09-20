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
    report_error("invalid dictionary key");
    return 0;
}


    /* --- KEY STATE --- */
<KEY_STATE>[ \t\r\n]+ ;

    /* Valid Keys: Quoted Strings (Single or Double) or Integers */
<KEY_STATE>\"[^\"]*\"|'[^']*'|[0-9]+ {
    BEGIN(COLON_STATE);
}

    /* Closing Brace inside KEY_STATE (e.g. empty dict {} or trailing comma before }) */
<KEY_STATE>"}" {
    if (brace_stack.empty()) {
        report_error("invalid dictionary key");
        return 0;
    }
    brace_stack.pop();
    if (brace_stack.empty()) {
        BEGIN(INITIAL);
    } else {
        BEGIN(AFTER_VAL_STATE);
    }
}

    /* Any invalid key token */
<KEY_STATE>. {
    report_error("invalid dictionary key");
    return 0;
}


    /* --- COLON STATE --- */
<COLON_STATE>[ \t\r\n]+ ;

<COLON_STATE>":" {
    BEGIN(VALUE_STATE);
}

    /* If another key/value starts without a colon separator */
<COLON_STATE>\"|'|[0-9]+ {
    report_error("missing pair separator");
    return 0;
}

<COLON_STATE>. {
    report_error("missing pair separator");
    return 0;
}


    /* --- VALUE STATE --- */
<VALUE_STATE>[ \t\r\n]+ ;

    /* Quoted Strings (Single or Double) */
<VALUE_STATE>\"[^\"]*\"|'[^']*' {
    BEGIN(AFTER_VAL_STATE);
}

    /* Literals: Integers, True, False, None */
<VALUE_STATE>[0-9]+|"True"|"False"|"None" {
    BEGIN(AFTER_VAL_STATE);
}

    /* Nested Dictionary */
<VALUE_STATE>"{" {
    brace_stack.push('{');
    BEGIN(KEY_STATE);
}

<VALUE_STATE>. {
    report_error("invalid dictionary key");
    return 0;
}


    /* --- AFTER VALUE STATE --- */
<AFTER_VAL_STATE>[ \t\r\n]+ ;

    /* Comma separator between pairs (or optional trailing comma) */
<AFTER_VAL_STATE>"," {
    BEGIN(KEY_STATE);
}

    /* Closing Brace */
<AFTER_VAL_STATE>"}" {
    if (brace_stack.empty()) {
        report_error("invalid dictionary key");
        return 0;
    }
    brace_stack.pop();
    if (brace_stack.empty()) {
        BEGIN(INITIAL);
    } else {
        BEGIN(AFTER_VAL_STATE);
    }
}

    /* Missing comma separator before next pair */
<AFTER_VAL_STATE>\"|'|[0-9]+ {
    report_error("missing pair separator");
    return 0;
}

<AFTER_VAL_STATE>. {
    report_error("missing pair separator");
    return 0;
}


    /* --- EOF HANDLING --- */
<<EOF>> {
    if (!has_error) {
        if (!brace_stack.empty()) {
            report_error("unmatched {");
        } else {
            cout << "Valid Python Dictionary" << endl;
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