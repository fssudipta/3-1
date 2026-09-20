#pragma once
#include "antlr4-runtime.h"
#include <bits/stdc++.h>

using namespace std;

class MyErrorListener : public antlr4::BaseErrorListener
{
public:
    int &errorCount;
    bool hadSyntaxError = false;
    MyErrorListener(int &count) : errorCount(count) {}

    void syntaxError(antlr4::Recognizer *, antlr4::Token *, size_t, size_t,
                     const string &, exception_ptr) override
    {
        hadSyntaxError = true;
    }
};