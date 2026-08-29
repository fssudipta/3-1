#include "SymbolTable.h"

SymbolTable::SymbolTable(int bucket_num) : bucket_num(bucket_num)
{
    curr_scope = new ScopeTable("1", bucket_num, nullptr);
}

SymbolTable::~SymbolTable()
{
    while (curr_scope != nullptr)
    {
        ScopeTable *temp = curr_scope;
        curr_scope = curr_scope->getParent_scope();
        delete temp;
    }
}

bool SymbolTable::can_exit_scope() const
{
    return (curr_scope != nullptr && curr_scope->getParent_scope() != nullptr);
}

void SymbolTable::enter_scope()
{
    ScopeTable *parent = curr_scope;
    string newID = parent->getUID() + "." + to_string(parent->nextChild());
    curr_scope = new ScopeTable(newID, bucket_num, parent);
}

void SymbolTable::exit_scope(ostream &out)
{
    if (!can_exit_scope())
        return;
    // print only the scope being exited (caller may print parent after)
    curr_scope->print(out);
    out << "\n";
    ScopeTable *temp = curr_scope;
    curr_scope = curr_scope->getParent_scope();
    delete temp;
}

void SymbolTable::exit_scope_silent()
{
    if (!can_exit_scope())
        return;
    ScopeTable *temp = curr_scope;
    curr_scope = curr_scope->getParent_scope();
    delete temp;
}

SymbolInfo *SymbolTable::Insert(SymbolInfo *symbol, ostream &out)
{
    if (!curr_scope->Insert(symbol, out))
    {
        return nullptr; // already exists, caller should delete the symbol
    }
    return symbol;
}

SymbolInfo *SymbolTable::lookUpCurrent(const string &name)
{
    return curr_scope->look_up(name, false, cout);
}

SymbolInfo *SymbolTable::lookUp(const string &name)
{
    ScopeTable *temp = curr_scope;
    while (temp != nullptr)
    {
        SymbolInfo *found = temp->look_up(name, false, cout);
        if (found)
            return found;
        temp = temp->getParent_scope();
    }
    return nullptr;
}

void SymbolTable::print_all(ostream &out) const
{
    ScopeTable *temp = curr_scope;
    while (temp != nullptr)
    {
        temp->print(out);
        temp = temp->getParent_scope();
        if (temp)
            out << "\n\n\n";
    }
}

void SymbolTable::print_current(ostream &out) const
{
    if (curr_scope)
        curr_scope->print(out);
}