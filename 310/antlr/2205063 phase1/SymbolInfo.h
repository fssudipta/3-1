#pragma once
#include <bits/stdc++.h>
using namespace std;

class SymbolInfo {
private:
    string name;
    string type;
    SymbolInfo* next;

    bool isArray;
    int arraySize;
    bool isFunc;
    bool isDefined;
    string returnType;
    vector<string> paramTypes;
    vector<string> paramNames;

public:
    SymbolInfo();
    SymbolInfo(const string& name, const string& type);
    ~SymbolInfo();

    void setName(const string& name);
    string getName() const;

    void setType(const string& type);
    string getType() const;

    void setNext(SymbolInfo* next);
    SymbolInfo* getNext() const;

    void setArray(bool val);
    bool getIsArray() const;
    void setArraySize(int size);
    int getArraySize() const;

    void setFunc(bool val);
    bool getIsFunc() const;

    bool getIsDefined() const;
    void setDefined(bool val);

    void setReturnType(const string& rt);
    string getReturnType() const;

    void addParam(const string& ptype, const string& pname ="");
    const vector<string>& getParamTypes() const;
    const vector<string>& getParamNames() const;
    int getParamCount() const;

    string toString() const;
};