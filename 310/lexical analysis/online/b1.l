%{
#include <iostream>
#include <fstream>
#include <string>
#include <sstream>
#include <algorithm>
#include "2205063_symbol_table.cpp"

using namespace std;

int line_count = 1;
int error_count = 0;

ofstream logout;
ofstream tokenout;
symbolTable *st;

string current_str_token = "";
string current_str_log = "";
int str_start_line = 0;

string current_char_log = "";
string current_char_val = "";
int char_start_line = 0;

string current_comment_log = "";
int comment_start_line = 0;

int lua_comment_start_line = 0;

void printToken(const string& token, const string& lexeme = "") {
    if (lexeme.empty()) {
        tokenout << "<" << token << "> ";
    } else {
        tokenout << "<" << token << ", " << lexeme << "> ";
    }
}

void printLog(const string& token, const string& lexeme) {
    logout << "Line no " << line_count << ": Token <" << token << "> Lexeme " << lexeme << " found\n\n";
}

char getEscapedChar(char c) {
    switch(c) {
        case 'n': return '\n';
        case 't': return '\t';
        case 'r': return '\r';
        case 'a': return '\a';
        case 'b': return '\b';
        case 'f': return '\f';
        case 'v': return '\v';
        case '0': return '\0';
        case '\'': return '\'';
        case '\"': return '\"';
        case '\\': return '\\';
        default: return c;
    }
}

%}

%option noyywrap

DIGIT [0-9]
LETTER [a-zA-Z_]
ID {LETTER}({LETTER}|{DIGIT})*
INT {DIGIT}+
FLOAT {DIGIT}+\.{DIGIT}+([eE][+-]?{DIGIT}+)?|{DIGIT}+[eE][+-]?{DIGIT}+
TOO_MANY_DECIMAL {DIGIT}*\.{DIGIT}*(\.{DIGIT}*)+
ILL_FORMED_NUM {DIGIT}*(\.{DIGIT}*)?[eE][+-]?{DIGIT}*\.{DIGIT}*
INVALID_ID_OR_NUM {DIGIT}+{LETTER}+

/* Octal & Hex Patterns */
OCTAL_CONST 0[0-7]+
HEX_CONST 0[xX][0-9a-fA-F]+

/* Invalid Octal & Hex Patterns */
INVALID_OCTAL 0[0-9]+
INVALID_HEX 0[xX][0-9a-zA-Z]*

%x SINGLE_LINE_COMMENT
%x MULTI_LINE_COMMENT
%x LUA_MULTI_COMMENT
%x STRING_STATE
%x CHAR_STATE

%%

[ \t\v\f\r]+ ; //ignore whitespace

\r?\n { line_count++; }

"if"        { printToken("IF"); printLog("IF", yytext); }
"else"      { printToken("ELSE"); printLog("ELSE", yytext); }
"for"       { printToken("FOR"); printLog("FOR", yytext); }
"while"     { printToken("WHILE"); printLog("WHILE", yytext); }
"do"        { printToken("DO"); printLog("DO", yytext); }
"break"     { printToken("BREAK"); printLog("BREAK", yytext); }
"continue"  { printToken("CONTINUE"); printLog("CONTINUE", yytext); }
"return"    { printToken("RETURN"); printLog("RETURN", yytext); }
"int"       { printToken("INT"); printLog("INT", yytext); }
"float"     { printToken("FLOAT"); printLog("FLOAT", yytext); }
"char"      { printToken("CHAR"); printLog("CHAR", yytext); }
"void"      { printToken("VOID"); printLog("VOID", yytext); }
"double"    { printToken("DOUBLE"); printLog("DOUBLE", yytext); }
"switch"    { printToken("SWITCH"); printLog("SWITCH", yytext); }
"case"      { printToken("CASE"); printLog("CASE", yytext); }
"default"   { printToken("DEFAULT"); printLog("DEFAULT", yytext); }

"+"|"-"     { printToken("ADDOP", yytext); printLog("ADDOP", yytext); }
"*"|"/"|"%" { printToken("MULOP", yytext); printLog("MULOP", yytext); }
"++"        { printToken("INCOP", yytext); printLog("INCOP", yytext); }

    /* Lua Multiline Comment Trigger */
"--[[" {
    BEGIN(LUA_MULTI_COMMENT);
    lua_comment_start_line = line_count;
}

"--"        { printToken("INCOP", yytext); printLog("INCOP", yytext); }

"<"|"<="|">"|">="|"=="|"!=" { printToken("RELOP", yytext); printLog("RELOP", yytext); }
"="         { printToken("ASSIGNOP", yytext); printLog("ASSIGNOP", yytext); }
"&&"|"||"   { printToken("LOGICOP", yytext); printLog("LOGICOP", yytext); }
"!"         { printToken("NOT", yytext); printLog("NOT", yytext); }
"("         { printToken("LPAREN", yytext); printLog("LPAREN", yytext); }
")"         { printToken("RPAREN", yytext); printLog("RPAREN", yytext); }
"{"         { 
                printToken("LCURL", yytext); 
                printLog("LCURL", yytext); 
                st->enter_scope(logout); 
            }
"}"         { 
                printToken("RCURL", yytext); 
                printLog("RCURL", yytext); 
                st->exit_scope(logout); 
            }
"["         { printToken("LTHIRD", yytext); printLog("LTHIRD", yytext); }
"]"         { printToken("RTHIRD", yytext); printLog("RTHIRD", yytext); }
","         { printToken("COMMA", yytext); printLog("COMMA", yytext); }
";"         { printToken("SEMICOLON", yytext); printLog("SEMICOLON", yytext); }

    /* Valid & Invalid Octal Constants */
{OCTAL_CONST} {
    printToken("CONST_OCT", yytext);
    logout << "Line no " << line_count << ": Token <CONST_OCT> Lexeme " << yytext << " found\n\n";
}

{INVALID_OCTAL} {
    logout << "Line no " << line_count << ": Invalid octal constant " << yytext << "\n\n";
    error_count++;
}

    /* Valid & Invalid Hexadecimal Constants */
{HEX_CONST} {
    printToken("CONST_HEX", yytext);
    logout << "Line no " << line_count << ": Token <CONST_HEX> Lexeme " << yytext << " found\n\n";
}

{INVALID_HEX} {
    logout << "Line no " << line_count << ": Invalid hexadecimal constant " << yytext << "\n\n";
    error_count++;
}

{INT} {
    printToken("CONST_INT", yytext);
    printLog("CONST_INT", yytext);
    st->Insert(yytext, "CONST_INT", logout);
}

{FLOAT} {
    printToken("CONST_FLOAT", yytext);
    printLog("CONST_FLOAT", yytext);
    st->Insert(yytext, "CONST_FLOAT", logout);
}

{ID} {
    printToken("ID", yytext);
    printLog("ID", yytext);
    st->Insert(yytext, "ID", logout);
}

{TOO_MANY_DECIMAL} {
    logout << "Error at line no " << line_count << ": Too many decimal points " << yytext << "\n\n";
    error_count++;
}

{ILL_FORMED_NUM} {
    logout << "Error at line no " << line_count << ": Ill formed number " << yytext << "\n\n";
    error_count++;
}

{INVALID_ID_OR_NUM} {
    logout << "Error at line no " << line_count << ": Invalid prefix on ID or invalid suffix on Number " << yytext << "\n\n";
    error_count++;
}

 /* char literal handling */
' {
    BEGIN(CHAR_STATE);
    current_char_log = "'";
    current_char_val = "";
    char_start_line = line_count;
}

<CHAR_STATE>\\n { current_char_log += yytext; current_char_val += '\n'; }
<CHAR_STATE>\\t { current_char_log += yytext; current_char_val += '\t'; }
<CHAR_STATE>\\r { current_char_log += yytext; current_char_val += '\r'; }
<CHAR_STATE>\\\\ { current_char_log += yytext; current_char_val += '\\'; }
<CHAR_STATE>\\' { current_char_log += yytext; current_char_val += '\''; }
<CHAR_STATE>\\\" { current_char_log += yytext; current_char_val += '\"'; }
<CHAR_STATE>\\a { current_char_log += yytext; current_char_val += '\a'; }
<CHAR_STATE>\\b { current_char_log += yytext; current_char_val += '\b'; }
<CHAR_STATE>\\f { current_char_log += yytext; current_char_val += '\f'; }
<CHAR_STATE>\\v { current_char_log += yytext; current_char_val += '\v'; }
<CHAR_STATE>\\0 { current_char_log += yytext; current_char_val += '\0'; }

<CHAR_STATE>' {
    current_char_log += "'";
    BEGIN(INITIAL);
    if (current_char_val.length() == 0) {
        logout << "Error at line no " << char_start_line << ": Empty character constant error " << current_char_log << "\n\n";
        error_count++;
    } else if (current_char_val.length() > 1) {
        logout << "Error at line no " << char_start_line << ": Multi character constant error " << current_char_log << "\n\n";
        error_count++;
    } else {
        printToken("CONST_CHAR", current_char_val);
        logout << "Line no " << char_start_line << ": Token <CONST_CHAR> Lexeme " << current_char_log << " found --> <CONST_CHAR, " << current_char_val << ">\n\n";
        st->Insert(current_char_log, "CONST_CHAR", logout);
    }
}

<CHAR_STATE>\r?\n {
    BEGIN(INITIAL);
    logout << "Error at line no " << char_start_line << ": Unterminated character " << current_char_log << "\n\n";
    error_count++;
    line_count++;
}

<CHAR_STATE><<EOF>> {
    BEGIN(INITIAL);
    logout << "Error at line no " << char_start_line << ": Unterminated character " << current_char_log << "\n\n";
    error_count++;
}

<CHAR_STATE>. {
    current_char_log += yytext;
    current_char_val += yytext;
}

 /* string handling */
\" {
    BEGIN(STRING_STATE);
    current_str_log = "\"";
    current_str_token = "";
    str_start_line = line_count;
}

<STRING_STATE>\\n { current_str_log += yytext; current_str_token += '\n'; }
<STRING_STATE>\\t { current_str_log += yytext; current_str_token += '\t'; }
<STRING_STATE>\\\\ { current_str_log += yytext; current_str_token += '\\'; }
<STRING_STATE>\\\" { current_str_log += yytext; current_str_token += '\"'; }

<STRING_STATE>\\\r?\n {
    current_str_log += yytext;
    line_count++;
}

<STRING_STATE>\r?\n {
    BEGIN(INITIAL);
    logout << "Error at line no " << str_start_line << ": Unterminated string " << current_str_log << "\n\n";
    error_count++;
    line_count++;
}

<STRING_STATE><<EOF>> {
    BEGIN(INITIAL);
    logout << "Error at line no " << str_start_line << ": Unterminated string " << current_str_log << "\n\n";
    error_count++;
}

<STRING_STATE>\" {
    current_str_log += "\"";
    BEGIN(INITIAL);
    printToken("STRING", current_str_token);
    logout << "Line no " << line_count << ": Token <STRING> Lexeme " << current_str_log << " found --> <STRING, " << current_str_token << ">\n\n";
}

<STRING_STATE>. {
    current_str_log += yytext;
    current_str_token += yytext;
}

 /* single line comment handlers */
"//" {
    BEGIN(SINGLE_LINE_COMMENT);
    current_comment_log = "//";
    comment_start_line = line_count;
}

<SINGLE_LINE_COMMENT>\\\r?\n {
    current_comment_log += yytext;
    line_count++;
}

<SINGLE_LINE_COMMENT>\r?\n {
    BEGIN(INITIAL);
    logout << "Line no " << line_count << ": Token <COMMENT> Lexeme " << current_comment_log << " found\n\n";
    line_count++;
}

<SINGLE_LINE_COMMENT><<EOF>> {
    BEGIN(INITIAL);
    logout << "Line no " << line_count << ": Token <COMMENT> Lexeme " << current_comment_log << " found\n\n";
}

<SINGLE_LINE_COMMENT>. {
    current_comment_log += yytext;
}

 /* multiline comment handlers */
"/*" {
    BEGIN(MULTI_LINE_COMMENT);
    current_comment_log = "/*";
    comment_start_line = line_count;
}

<MULTI_LINE_COMMENT>"*/" {
    current_comment_log += "*/";
    BEGIN(INITIAL);
    logout << "Line no " << comment_start_line << ": Token <COMMENT> Lexeme " << current_comment_log << " found\n\n";
}

<MULTI_LINE_COMMENT>\r?\n {
    current_comment_log += yytext;
    line_count++;
}

<MULTI_LINE_COMMENT><<EOF>> {
    BEGIN(INITIAL);
    logout << "Error at line no " << comment_start_line << ": Unterminated comment " << current_comment_log << "\n\n";
    error_count++;
}

<MULTI_LINE_COMMENT>. {
    current_comment_log += yytext;
}

 /* Lua Multiline Comment Handler */
<LUA_MULTI_COMMENT>"]]" {
    BEGIN(INITIAL);
    logout << "Line no " << lua_comment_start_line << ": Lua multiline comment ending at line " << line_count << " found\n\n";
}

<LUA_MULTI_COMMENT>\r?\n {
    line_count++;
}

<LUA_MULTI_COMMENT>. ;

<LUA_MULTI_COMMENT><<EOF>> {
    BEGIN(INITIAL);
    logout << "Line no " << lua_comment_start_line << ": Unfinished Lua multiline comment\n\n";
    error_count++;
}

 /* unrecognized handlers */
. {
    logout << "Error at line no " << line_count << ": Unrecognized character " << yytext << "\n\n";
    error_count++;
}

%%

int main(int argc, char* argv[]) {
    if (argc < 2) {
        cerr << "Please provide an input file.\n";
        return 1;
    }

    FILE *fin = fopen(argv[1], "r");
    if (!fin) {
        cerr << "Cannot open input file.\n";
        return 1;
    }

    logout.open("log.txt");
    tokenout.open("token.txt");

    st = new symbolTable(7, logout);

    yyin = fin;
    yylex();

    st->print_all(logout);

    logout << "Total lines: " << line_count << "\n";
    logout << "Total errors: " << error_count << "\n";

    fclose(fin);
    logout.close();
    tokenout.close();

    delete st;
    return 0;
}