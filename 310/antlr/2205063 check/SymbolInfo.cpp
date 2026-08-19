#include "SymbolInfo.h"

SymbolInfo::SymbolInfo() : next(nullptr), isArray(false), arraySize(0),
                           isFunc(false), isDefined(false) {}

SymbolInfo::SymbolInfo(const string &name, const string &type)
    : name(name), type(type), next(nullptr),
      isArray(false), arraySize(0), isFunc(false), isDefined(false) {}

SymbolInfo::~SymbolInfo() {}

void SymbolInfo::setName(const string &name) { this->name = name; }
string SymbolInfo::getName() const { return name; }

void SymbolInfo::setType(const string &type) { this->type = type; }
string SymbolInfo::getType() const { return type; }

void SymbolInfo::setNext(SymbolInfo *next) { this->next = next; }
SymbolInfo *SymbolInfo::getNext() const { return next; }

void SymbolInfo::setArray(bool val) { isArray = val; }
bool SymbolInfo::getIsArray() const { return isArray; }
void SymbolInfo::setArraySize(int size) { arraySize = size; }
int SymbolInfo::getArraySize() const { return arraySize; }

void SymbolInfo::setFunc(bool val) { isFunc = val; }
bool SymbolInfo::getIsFunc() const { return isFunc; }
void SymbolInfo::setDefined(bool val) { isDefined = val; }
bool SymbolInfo::getIsDefined() const { return isDefined; }
void SymbolInfo::setReturnType(const string &rt) { returnType = rt; }
string SymbolInfo::getReturnType() const { return returnType; }

void SymbolInfo::addParam(const string &ptype, const string &pname)
{
    paramTypes.push_back(ptype);
    paramNames.push_back(pname);
}
const vector<string> &SymbolInfo::getParamTypes() const { return paramTypes; }
const vector<string> &SymbolInfo::getParamNames() const { return paramNames; }
int SymbolInfo::getParamCount() const { return (int)paramTypes.size(); }

string SymbolInfo::toString() const
{
    return "< " + name + " , ID >";
}