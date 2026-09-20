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

%x COMMAND_SEEN
%x INSIDE_BRACE

%%

    /* --- INITIAL STATE --- */

    /* Matches supported commands */
"\\textbf"|"\\textit"|"\\section" {
    BEGIN(COMMAND_SEEN);
}

    /* Matches any unsupported LaTeX command */
"\\"[a-zA-Z]+ {
    report_error("unsupported command");
    return 0;
}

    /* Standalone opening brace outside command context */
"{" {
    brace_stack.push('{');
    BEGIN(INSIDE_BRACE);
}

    /* Unmatched closing brace */
"}" {
    report_error("unmatched }");
    return 0;
}

    /* Ignore standard text outside commands */
[^\\{\}\r\n]+ ;
\r?\n ;

    /* --- COMMAND_SEEN STATE --- */
    /* Allows optional whitespace/newlines between command and its brace */
<COMMAND_SEEN>[ \t\r\n]+ ;

<COMMAND_SEEN>"{" {
    brace_stack.push('{');
    BEGIN(INSIDE_BRACE);
}

    /* Command not followed by opening brace */
<COMMAND_SEEN>. {
    report_error("command not followed by brace block");
    return 0;
}

<COMMAND_SEEN><<EOF>> {
    report_error("command not followed by brace block");
    return 0;
}

    /* --- INSIDE_BRACE STATE --- */

    /* Nested command inside a brace block */
<INSIDE_BRACE>"\\textbf"|"<INSIDE_BRACE>\\textit"|"<INSIDE_BRACE>\\section" {
    BEGIN(COMMAND_SEEN);
}

<INSIDE_BRACE>"\\"[a-zA-Z]+ {
    report_error("unsupported command");
    return 0;
}

<INSIDE_BRACE>"{" {
    brace_stack.push('{');
}

<INSIDE_BRACE>"}" {
    if (brace_stack.empty()) {
        report_error("unmatched }");
        return 0;
    }
    brace_stack.pop();

    if (brace_stack.empty()) {
        BEGIN(INITIAL);
    }
}

    /* Ignore text inside braces */
<INSIDE_BRACE>[^\\{\}\r\n]+ ;
<INSIDE_BRACE>\r?\n ;

    /* --- EOF HANDLING --- */
<<EOF>> {
    if (!has_error) {
        if (!brace_stack.empty()) {
            report_error("unmatched {");
        } else {
            cout << "Valid LaTeX syntax" << endl;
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