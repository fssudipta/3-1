%{
#include <iostream>
#include <fstream>
#include <string>

using namespace std;

int line_count = 1;
int error_count = 0;
int multiline_start_line = 0;

string current_multiline_str = "";
char multiline_delimiter = '\0'; // '\'' or '"'

ofstream tokenout;
ofstream logout;

// Function to convert escape sequences inside multiline strings
string process_escapes(const string& str) {
    string result = "";
    for (size_t i = 0; i < str.length(); i++) {
        if (str[i] == '\\' && i + 1 < str.length()) {
            switch (str[i + 1]) {
                case 'n': result += '\n'; i++; break;
                case 't': result += '\t'; i++; break;
                case '\\': result += '\\'; i++; break;
                case '\'': result += '\''; i++; break;
                case '\"': result += '\"'; i++; break;
                default: result += str[i]; break;
            }
        } else {
            result += str[i];
        }
    }
    return result;
}
%}

%option noyywrap

%x MULTILINE_STRING_STATE

/* Regex Definitions for Numbers */
DIGIT       [0-9]
INT_NUM     {DIGIT}+
EXPONENT    ([eE][+-]?{DIGIT}+)
FLOAT_NUM   ({DIGIT}+\.{DIGIT}*|\.{DIGIT}+){EXPONENT}?|{DIGIT}+{EXPONENT}

/* Valid Suffix Patterns */
UINT_SUF    [uU]
LONG_SUF    [lL]
ULONG_SUF   ([uU][lL]|[lL][uU])
FLOAT_SUF   [fF]

%%

    /* --- PYTHON-STYLE MULTILINE STRINGS --- */

"'''" {
    BEGIN(MULTILINE_STRING_STATE);
    multiline_delimiter = '\'';
    multiline_start_line = line_count;
    current_multiline_str = "";
}

"\"\"\"" {
    BEGIN(MULTILINE_STRING_STATE);
    multiline_delimiter = '"';
    multiline_start_line = line_count;
    current_multiline_str = "";
}

    /* Handling inside MULTILINE_STRING_STATE */
<MULTILINE_STRING_STATE>"'''" {
    if (multiline_delimiter == '\'') {
        string processed = process_escapes(current_multiline_str);
        tokenout << "<MULTILINE_STRING, " << processed << ">\n";
        logout << "Line no " << multiline_start_line << ": Token <MULTILINE_STRING> ending at line " << line_count << " found\n";
        BEGIN(INITIAL);
    } else {
        // Mis-matched closing quote type inside string treated as text content
        current_multiline_str += "'''";
    }
}

<MULTILINE_STRING_STATE>"\"\"\"" {
    if (multiline_delimiter == '"') {
        string processed = process_escapes(current_multiline_str);
        tokenout << "<MULTILINE_STRING, " << processed << ">\n";
        logout << "Line no " << multiline_start_line << ": Token <MULTILINE_STRING> ending at line " << line_count << " found\n";
        BEGIN(INITIAL);
    } else {
        current_multiline_str += "\"\"\"";
    }
}

<MULTILINE_STRING_STATE>\r?\n {
    current_multiline_str += "\n";
    line_count++;
}

<MULTILINE_STRING_STATE>. {
    current_multiline_str += yytext[0];
}

<MULTILINE_STRING_STATE><<EOF>> {
    logout << "Line no " << multiline_start_line << ": Multiline string: Delimiter mismatch\n";
    error_count++;
    BEGIN(INITIAL);
}


    /* --- NUMERIC CONSTANTS WITH SUFFIXES --- */

    /* Unsigned Long Integers */
{INT_NUM}{ULONG_SUF} {
    tokenout << "<CONST_ULONG, " << yytext << ">\n";
    logout << "Line no " << line_count << ": Token <CONST_ULONG> Lexeme " << yytext << " found\n";
}

    /* Unsigned Integers */
{INT_NUM}{UINT_SUF} {
    tokenout << "<CONST_UINT, " << yytext << ">\n";
    logout << "Line no " << line_count << ": Token <CONST_UINT> Lexeme " << yytext << " found\n";
}

    /* Long Integers */
{INT_NUM}{LONG_SUF} {
    tokenout << "<CONST_LONG_INT, " << yytext << ">\n";
    logout << "Line no " << line_count << ": Token <CONST_LONG_INT> Lexeme " << yytext << " found\n";
}

    /* Floating Point Numbers with Scientific Notation and Suffixes */
{FLOAT_NUM}{FLOAT_SUF} {
    if (string(yytext).find('e') != string::npos || string(yytext).find('E') != string::npos) {
        tokenout << "<CONST_SCI_FLOAT, " << yytext << ">\n";
        logout << "Line no " << line_count << ": Token <CONST_SCI_FLOAT> Lexeme " << yytext << " found\n";
    } else {
        tokenout << "<CONST_FLOAT, " << yytext << ">\n";
        logout << "Line no " << line_count << ": Token <CONST_FLOAT> Lexeme " << yytext << " found\n";
    }
}

    /* Floating Point Numbers with Long Suffix (L/l) */
{FLOAT_NUM}{LONG_SUF} {
    tokenout << "<CONST_LONG_FLOAT, " << yytext << ">\n";
    logout << "Line no " << line_count << ": Token <CONST_LONG_FLOAT> Lexeme " << yytext << " found\n";
}

    /* Plain Integers and Floats (fallback to standard Offline definitions) */
{INT_NUM} {
    tokenout << "<CONST_INT, " << yytext << ">\n";
    logout << "Line no " << line_count << ": Token <CONST_INT> Lexeme " << yytext << " found\n";
}

{FLOAT_NUM} {
    tokenout << "<CONST_FLOAT, " << yytext << ">\n";
    logout << "Line no " << line_count << ": Token <CONST_FLOAT> Lexeme " << yytext << " found\n";
}

    /* Catch Invalid Suffixes (Greedy match to consume invalid lexeme as one unit) */
({INT_NUM}|{FLOAT_NUM})[a-zA-Z0-9_]+ {
    logout << "Line no " << line_count << ": Invalid numeric suffix in " << yytext << "\n";
    error_count++;
}


    /* --- CHARACTER CONSTANTS & OTHER RULES --- */

'\\.'|'[^'\n\r]' {
    tokenout << "<CONST_CHAR, " << yytext << ">\n";
    logout << "Line no " << line_count << ": Token <CONST_CHAR> Lexeme " << yytext << " found\n";
}

\r?\n {
    line_count++;
}

[ \t]+ ;

. ;

%%

int main(int argc, char* argv[]) {
    if (argc > 1) {
        FILE *fin = fopen(argv[1], "r");
        if (fin) {
            yyin = fin;
        }
    }

    tokenout.open("token.txt");
    logout.open("log.txt");

    yylex();

    logout << "Total lines: " << line_count << "\n";
    logout << "Total errors: " << error_count << "\n";

    tokenout.close();
    logout.close();
    return 0;
}