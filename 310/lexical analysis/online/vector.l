%{
#include <iostream>
#include <fstream>
#include <string>
#include <algorithm>

using namespace std;

int line_count = 1;
ofstream logout;

string current_lexeme = "";
int angle_bracket_depth = 0;
bool line_has_error = false;

// Helper to remove all whitespace from the stored vector lexeme
string sanitize_lexeme(const string& str) {
    string result = "";
    for (char c : str) {
        if (c != ' ' && c != '\t' && c != '\r' && c != '\n') {
            result += c;
        }
    }
    return result;
}

void reset_line_state() {
    current_lexeme = "";
    angle_bracket_depth = 0;
    line_has_error = false;
}
%}

%option noyywrap

%x VECTOR_STATE
%x ERROR_LINE_STATE

WS [ \t]
ELEMENT_TYPE "int"|"float"|"double"|"char"

%%

    /* Matches the start of a vector declaration */
"vector"{WS}*"<" {
    BEGIN(VECTOR_STATE);
    reset_line_state();
    current_lexeme += yytext;
    angle_bracket_depth = 1;
}

    /* Nested opening vector tag: vector< */
<VECTOR_STATE>"vector"{WS}*"<" {
    current_lexeme += yytext;
    angle_bracket_depth++;
}

    /* Base element types */
<VECTOR_STATE>{ELEMENT_TYPE} {
    current_lexeme += yytext;
}

    /* Closing angle brackets */
<VECTOR_STATE>">" {
    current_lexeme += yytext;
    angle_bracket_depth--;

    if (angle_bracket_depth == 0) {
        // Full vector successfully closed! Check if extra trailing garbage exists on the line.
        // We will finalize printing when reaching newline or space-only till end of line.
    }
}

    /* Whitespace inside vector declaration */
<VECTOR_STATE>{WS}+ {
    current_lexeme += yytext;
}

    /* Invalid token or mismatch inside vector declaration */
<VECTOR_STATE>[^\r\n] {
    line_has_error = true;
}

    /* End of line processing for VECTOR_STATE */
<VECTOR_STATE>\r?\n {
    if (!line_has_error && angle_bracket_depth == 0) {
        logout << "Line No. " << line_count << ": Token <VECTOR_TYPE> Lexeme " 
               << sanitize_lexeme(current_lexeme) << " found\n";
    } else {
        logout << "Line No. " << line_count << ": Error in <VECTOR_TYPE> declaration\n";
    }

    BEGIN(INITIAL);
    line_count++;
    reset_line_state();
}

    /* Non-vector inputs processing */
[^\r\n] {
    BEGIN(ERROR_LINE_STATE);
}

<ERROR_LINE_STATE>[^\r\n] ;

<ERROR_LINE_STATE>\r?\n {
    logout << "Line No. " << line_count << ": Invalid input\n";
    BEGIN(INITIAL);
    line_count++;
}

    /* Empty lines */
\r?\n {
    line_count++;
}

%%

int main(int argc, char* argv[]) {
    if (argc > 1) {
        FILE *fin = fopen(argv[1], "r");
        if (fin) {
            yyin = fin;
        }
    }

    logout.open("log.txt");

    yylex();

    logout.close();
    return 0;
}