%{
#include <iostream>
#include <fstream>
#include <string>
#include <stack>

using namespace std;

stack<string> tag_stack;

void check_closing(const string& closing_tag, const string& expected_opening) {
    if (tag_stack.empty()) {
        cout << "Invalid HTML: tag mismatch " << closing_tag << endl;
        exit(0);
    }

    string last_tag = tag_stack.top();
    tag_stack.pop();

    if (last_tag != expected_opening) {
        cout << "Invalid HTML: tag mismatch " << closing_tag << endl;
        exit(0);
    }
}
%}

%option noyywrap

%%

"<html>"  { tag_stack.push("<html>"); }
"<head>"  { tag_stack.push("<head>"); }
"<body>"  { tag_stack.push("<body>"); }
"<p>"     { tag_stack.push("<p>"); }

"</html>" { check_closing("</html>", "<html>"); }
"</head>" { check_closing("</head>", "<head>"); }
"</body>" { check_closing("</body>", "<body>"); }
"</p>"    { check_closing("</p>", "<p>"); }

    /* Match any other unsupported tag patterns like <tag> or </tag> */
"</"[a-zA-Z0-9_]+">" {
    cout << "Invalid HTML: unsupported tag " << yytext << endl;
    exit(0);
}

"<"[a-zA-Z0-9_]+">" {
    cout << "Invalid HTML: unsupported tag " << yytext << endl;
    exit(0);
}

    /* Ignore text content, whitespace, and newlines between tags */
.|\n ;

%%

int main(int argc, char* argv[]) {
    if (argc > 1) {
        FILE *fin = fopen(argv[1], "r");
        if (fin) {
            yyin = fin;
        }
    }

    yylex();

    // After EOF, verify if any unclosed tags remain on the stack
    if (!tag_stack.empty()) {
        cout << "Invalid HTML: missing closing tag for " << tag_stack.top() << endl;
    } else {
        cout << "Valid HTML structure" << endl;
    }

    return 0;
}