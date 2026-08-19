#include "ScopeTable.h"

int hashOf(const string &name, int numBuckets)
{
    unsigned long sum = 0;
    for (char c : name)
        sum += (unsigned char)c;
    return (int)(sum % numBuckets);
}

ScopeTable::ScopeTable(const string &uid, int total_buckets, ScopeTable *parent_scope)
    : uid(uid), total_buckets(total_buckets), parent_scope(parent_scope), childcount(1)
{
    symbol_list = new SymbolInfo *[total_buckets];
    for (int i = 0; i < total_buckets; i++)
    {
        symbol_list[i] = nullptr;
    }
}

ScopeTable::~ScopeTable()
{
    for (int i = 0; i < total_buckets; i++)
    {
        SymbolInfo *temp = symbol_list[i];
        while (temp != nullptr)
        {
            SymbolInfo *next = temp->getNext();
            delete temp;
            temp = next;
        }
    }
    delete[] symbol_list;
}

ScopeTable *ScopeTable::getParent_scope() const { return parent_scope; }
string ScopeTable::getUID() const { return uid; }
int ScopeTable::nextChild() { return childcount++; }

SymbolInfo *ScopeTable::look_up(const string &name, bool print_found, ostream &out)
{
    int bucket = hashOf(name, total_buckets);
    SymbolInfo *temp = symbol_list[bucket];
    int pos = 0;
    while (temp != nullptr)
    {
        if (temp->getName() == name)
        {
            if (print_found)
            {
                out << "\t" << name << " already exists in ScopeTable# " << uid
                    << " at position " << bucket << ", " << pos << "\n";
            }
            return temp;
        }
        pos++;
        temp = temp->getNext();
    }
    return nullptr;
}

bool ScopeTable::Insert(SymbolInfo *symbol, ostream &out)
{
    if (look_up(symbol->getName(), true, out) != nullptr)
    {
        return false;
    }
    int bucket = hashOf(symbol->getName(), total_buckets);
    if (symbol_list[bucket] == nullptr)
    {
        symbol_list[bucket] = symbol;
    }
    else
    {
        SymbolInfo *temp = symbol_list[bucket];
        while (temp->getNext() != nullptr)
        {
            temp = temp->getNext();
        }
        temp->setNext(symbol);
    }
    return true;
}

// FORMAT MILESENA AMMU

void ScopeTable::print(ostream &out) const
{
    out << "ScopeTable # " << uid << "\n";
    for (int i = 0; i < total_buckets; i++)
    {
        if (symbol_list[i] != nullptr)
        {
            out << " " << i << " --> ";
            SymbolInfo *temp = symbol_list[i];
            while (temp != nullptr)
            {
                out << temp->toString();
                if (!temp->getIsFunc())
                    out << " ";
                temp = temp->getNext();
            }
            out << "\n";
        }
    }
}