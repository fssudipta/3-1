%{
#include <iostream>
#include <string>

using namespace std;

int line_no = 1;
int expected_stars = -1;  
int expected_pluses = 1;
bool has_error = false;

void validate_line(const string& line) {
    if (has_error) return;

    size_t left_stars = 0;
    size_t right_stars = 0;
    size_t pluses = 0;
    size_t i = 0;

    while (i < line.length() && line[i] == '*') {
        left_stars++;
        i++;
    }

    while (i < line.length() && line[i] == '+') {
        pluses++;
        i++;
    }

    while (i < line.length() && line[i] == '*') {
        right_stars++;
        i++;
    }

    if (i != line.length()) {
        cout << "Error at line " << line_no << ": Invalid character or format" << endl;
        has_error = true;
        return;
    }

    if (left_stars != right_stars) {
        cout << "Error at line " << line_no << ": Stars on left and right not equal" << endl;
        has_error = true;
        return;
    }

    // Check 2: First line initialization or subsequent plus count check
    if (expected_stars == -1) {
        if (pluses != 1) {
            cout << "Error at line " << line_no << ": Number of pluses incorrect" << endl;
            has_error = true;
            return;
        }
        expected_stars = left_stars;
    } else {
        if (pluses != expected_pluses) {
            cout << "Error at line " << line_no << ": Number of pluses incorrect" << endl;
            has_error = true;
            return;
        }
    }

    // Prepare expected values for the NEXT line
    expected_stars--;
    expected_pluses += 2;
}
%}

%option noyywrap

%%

[*\+]+ {
    validate_line(yytext);
    if (has_error) return 0;
}

[^\r\n] {
    // Any line containing invalid characters (e.g. letters, spaces, etc.)
    cout << "Error at line " << line_no << ": Invalid character or format" << endl;
    has_error = true;
    return 0;
}

\r?\n {
    line_no++;
}

<<EOF>> {
    if (!has_error) {
        // If we hit EOF before stars reach -1, the pyramid was not finished
        if (expected_stars >= 0) {
            cout << "Error at line " << line_no - 1 << ": Unexpected end of file; incomplete pyramid" << endl;
        } else if (expected_stars == -1) {
            // Empty file case
            cout << "Error at line 1: Unexpected end of file; incomplete pyramid" << endl;
        } else if (expected_stars == -2) {
            // expected_stars == -2 means the last line had 0 stars, which is valid!
            cout << "Pattern matched successfully!" << endl;
        } else {
            // expected_stars < -2 means extra lines with no stars were provided
            cout << "Error at line " << line_no - 1 << ": Last line must have no stars" << endl;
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