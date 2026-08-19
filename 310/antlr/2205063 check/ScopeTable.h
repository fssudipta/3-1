#pragma once
#include "SymbolInfo.h"
#include <bits/stdc++.h>

using namespace std;

int hashOf(const string &name, int numBuckets);

class ScopeTable
{
private:
    string uid;
    int childcount;
    int total_buckets;
    SymbolInfo **symbol_list;
    ScopeTable *parent_scope;

public:
    ScopeTable(const string &uid, int total_buckets, ScopeTable *parent_scope);
    ~ScopeTable();

    ScopeTable *getParent_scope() const;
    string getUID() const;
    int nextChild();

    SymbolInfo *look_up(const string &name, bool print_found, ostream &out);
    bool Insert(SymbolInfo *symbol, ostream &out);
    void print(ostream &out) const;
};