#include <iostream>
#include <fstream>
#include <string>
#include <vector>
#include "antlr4-runtime.h"
#include "CSubsetLexer.h"
#include "CSubsetParser.h"
#include "MyVisitor.h"

using namespace antlr4;
using namespace std;

ofstream lexLogFile; // used by Lexer.g4

// error happened or not
class SilentErrorListener : public antlr4::BaseErrorListener
{
public:
    bool hadSyntaxError = false;
    void syntaxError(antlr4::Recognizer *, antlr4::Token *, size_t, size_t,
                     const string &, exception_ptr) override
    {
        hadSyntaxError = true;
    }
};

// only for error 5 khoda
static bool isTypeTok(antlr4::Token *t)
{
    string s = t->getText();
    return s == "int" || s == "float" || s == "void";
}

static bool isOpTok(const string &s)
{
    return s == "+" || s == "-" || s == "*" || s == "/" || s == "%";
}

static string joinNoSpace(vector<antlr4::Token *> v)
{
    string r;
    for (auto t : v)
        r += t->getText();
    return r;
}

static void detectSyntaxErrors(antlr4::CommonTokenStream &tokens,
                               ostream &log, ostream &err, int &count)
{
    auto all = tokens.getTokens();
    auto report = [&](size_t line, const string &msg)
    {
        string full = "Error at line " + to_string(line) + ": " + msg;
        err << full << "\n\n";
        log << full << "\n\n";
        count++;
    };

    for (size_t i = 0; i < all.size(); ++i)
    {
        antlr4::Token *t = all[i];
        const string s = t->getText();

        // function head:  type ID (...) then parameter list problems 
        if (isTypeTok(t) && i + 2 < all.size() &&
            all[i + 1]->getType() == CSubsetLexer::ID &&
            all[i + 2]->getText() == "(")
        {

            string fname = all[i + 1]->getText();
            size_t j = i + 3;
            int depth = 1, paramIndex = 0;
            bool expectName = false;

            while (j < all.size() && depth > 0)
            {
                const string p = all[j]->getText();
                if (p == "(")
                    depth++;
                else if (p == ")")
                {
                    depth--;
                    if (depth == 0)
                        break;
                }
                else if (depth == 1)
                {
                    if (isTypeTok(all[j]))
                    {
                        paramIndex++;
                        expectName = true;
                    }
                    else if (p == ",")
                        expectName = false;
                    else if (all[j]->getType() == CSubsetLexer::ID)
                        expectName = false;
                    else if (isOpTok(p) || p == "=")
                    {
                        size_t k = j;
                        string collected;
                        while (k < all.size() &&
                               all[k]->getText() != "," && all[k]->getText() != ")")
                        {
                            if (!collected.empty())
                                collected += " ";
                            collected += all[k]->getText();
                            ++k;
                        }
                        string before = (k < all.size() && all[k]->getText() == ")") ? ")" : ",";
                        report(all[j]->getLine(),
                               "syntax error, unexpected token(s) '" + collected + "' before '" + before + "'");
                        if (expectName)
                        {
                            report(all[j]->getLine(),
                                   to_string(paramIndex) + "th parameter's name not given in function definition of " + fname);
                            expectName = false;
                        }
                        j = k;
                        continue;
                    }
                }
                ++j;
            }
            if (j < all.size())
                i = j;
            continue;
        }

        // declaration list:  int x-y,z;  
        if (isTypeTok(t))
        {
            size_t j = i + 1;
            int depth = 0;
            while (j < all.size() && all[j]->getText() != ";")
            {
                const string p = all[j]->getText();
                if (p == "(")
                    depth++;
                else if (p == ")")
                    depth--;
                else if (depth == 0 && (p == "-" || p == "+") &&
                         j + 1 < all.size() && all[j + 1]->getType() == CSubsetLexer::ID)
                {
                    report(all[j]->getLine(),
                           "syntax error, unexpected token(s) '" + p + " " + all[j + 1]->getText() + "' in declaration list");
                    j += 2;
                    continue;
                }
                ++j;
            }
        }

        // expression: operator directly followed by '=' 
        if (isOpTok(s) && i + 1 < all.size() && all[i + 1]->getText() == "=")
        {
            report(t->getLine(), "syntax error, invalid operand '=' after '" + s + "'");

            // fragment before the operator, back to the statement start
            size_t st = i;
            while (st > 0 && all[st - 1]->getText() != ";" &&
                   all[st - 1]->getText() != "{" && all[st - 1]->getText() != "}")
                --st;
            vector<antlr4::Token *> f1(all.begin() + st, all.begin() + i);

            // fragment after the '=', until end of that line / ';'
            size_t e = i + 2;
            while (e < all.size() && all[e]->getLine() == all[i + 1]->getLine() &&
                   all[e]->getText() != ";")
                ++e;
            vector<antlr4::Token *> f2(all.begin() + i + 2, all.begin() + e);

            if (!f1.empty())
                report(t->getLine(), "syntax error, missing ';' after expression '" + joinNoSpace(f1) + "'");
            if (!f2.empty())
                report(all[i + 1]->getLine(), "syntax error, missing ';' after expression '" + joinNoSpace(f2) + "'");

            i = e;
            continue;
        }
    }
}

int main(int argc, const char *argv[])
{
    if (argc < 2)
    {
        cerr << "Usage: " << argv[0] << " <input_file>" << endl;
        return 1;
    }
    ifstream inputFile(argv[1]);
    if (!inputFile.is_open())
    {
        cerr << "Error opening input file: " << argv[1] << endl;
        return 1;
    }

    ofstream logFile("log.txt");
    ofstream errorFile("error.txt");
    if (!logFile.is_open() || !errorFile.is_open())
    {
        cerr << "Error creating log/error files" << endl;
        return 1;
    }

    // clear previous lex log
    ofstream clearLex("lexLogFile.txt", ios::trunc);
    clearLex.close();

    ANTLRInputStream input(inputFile);
    CSubsetLexer lexer(&input);
    CommonTokenStream tokens(&lexer);
    CSubsetParser parser(&tokens);

    MyVisitor visitor(logFile, errorFile, 30);

    // silent listeners
    parser.removeErrorListeners();
    lexer.removeErrorListeners();
    SilentErrorListener listener;
    parser.addErrorListener(&listener);
    lexer.addErrorListener(&listener);

    CSubsetParser::StartContext *tree = parser.start();

    // custom syntax error file
    int syntaxErrors = 0;
    detectSyntaxErrors(tokens, logFile, errorFile, syntaxErrors);
    visitor.errorCount += syntaxErrors;

    // line count, skip EOF token
    int lines = 0;
    const auto &allTokens = tokens.getTokens();
    if (!allTokens.empty())
    {
        size_t idx = allTokens.size() - 1;
        if (allTokens[idx]->getType() == Token::EOF && idx > 0)
            idx--;
        lines = allTokens[idx]->getLine();
    }
    visitor.totalLines = lines;


    // syntax error na thaklei tree visit nahole segfault hoy
    if (syntaxErrors == 0)
    {
        visitor.visit(tree);
    }

    cout << "Parsing completed." << endl;
    cout << "Errors: " << visitor.errorCount << endl;

    inputFile.close();
    logFile.close();
    errorFile.close();
    if (lexLogFile.is_open())
        lexLogFile.close();
    return 0;
}