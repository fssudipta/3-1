#pragma once
#include "ScopeTable.h"
#include <bits/stdc++.h>

using namespace std;

class SymbolTable
{
private:
    ScopeTable *curr_scope;
    int bucket_num;

public:
    SymbolTable(int bucket_num);
    ~SymbolTable();

    bool can_exit_scope() const;
    void enter_scope();
    void exit_scope(ostream &out); // prints before deleting
    void exit_scope_silent();      // extra nested coumpouns statement er jonno

    // insert new sumbol, returns inserted symbolinfo or nullptr
    SymbolInfo *Insert(SymbolInfo *symbol, ostream &out);

    // in currscope only
    SymbolInfo *lookUpCurrent(const string &name);

    // in all scopes
    SymbolInfo *lookUp(const string &name);

    void print_all(ostream &out) const;
    void print_current(ostream &out) const;
};
