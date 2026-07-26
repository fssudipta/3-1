#include <bits/stdc++.h>
using namespace std;

unsigned int sdbmHash(const char *p) 
{ 
    unsigned int hash = 0; 
    auto *str = (unsigned char *) p; 
    int c{}; 
    while ((c = *str++)) { 
        hash = c + (hash << 6) + (hash << 16) - hash; 
    } 
    return hash; 
}

class symbolInfo
{
private:
    string name;
    string type;
    symbolInfo *next;

public:
    symbolInfo() : next(nullptr) {}
    symbolInfo(string name, string type)
    {
        this->name = name;
        this->type = type;
        this->next = nullptr;
    }
    ~symbolInfo() {}

    void setName(string name) { this->name = name; }
    string getName() { return name; }
    void setType(string type) { this->type = type; }
    string getType() { return type; }
    void setNext(symbolInfo *next) { this->next = next; }
    symbolInfo *getNext() { return next; }
};

class scopeTable
{
private:
    string uid;
    int childcount;
    int total_buckets;
    symbolInfo **symbol_list;
    scopeTable *parent_scope;

public:
    scopeTable(string uid, int total_buckets, scopeTable *parent_scope)
    {
        this->uid = uid;
        this->total_buckets = total_buckets;
        this->parent_scope = parent_scope;
        this->childcount = 1;
        symbol_list = new symbolInfo *[total_buckets];
        for (int i = 0; i < total_buckets; i++)
        {
            symbol_list[i] = nullptr;
        }
    }

    ~scopeTable()
    {
        for (int i = 0; i < total_buckets; i++)
        {
            symbolInfo *temp = symbol_list[i];
            while (temp != nullptr)
            {
                symbolInfo *next = temp->getNext();
                delete temp;
                temp = next;
            }
        }
        delete[] symbol_list;
    }

    scopeTable *getParent_scope() { return parent_scope; }
    string getUID() { return uid; }
    int nextChild() { return childcount++; }

    symbolInfo *look_up(string name, bool print_found, ostream &out)
    {
        int bucket = sdbmHash(name.c_str()) % total_buckets;
        symbolInfo *temp = symbol_list[bucket];
        int pos = 0;
        while (temp != nullptr)
        {
            if (temp->getName() == name)
            {
                if (print_found)
                {
                    out << "< " << name << " : " << temp->getType() << " > already exists in ScopeTable# " << uid << " at position " << bucket << ", " << pos << "\n\n";
                }
                return temp;
            }
            pos++;
            temp = temp->getNext();
        }
        return nullptr;
    }

    bool Insert(symbolInfo *symbol, ostream &out)
    {
        if (look_up(symbol->getName(), true, out) != nullptr)
        {
            return false;
        }
        int bucket = sdbmHash(symbol->getName().c_str()) % total_buckets;
        int pos = 1;
        if (symbol_list[bucket] == nullptr)
        {
            symbol_list[bucket] = symbol;
        }
        else
        {
            symbolInfo *temp = symbol_list[bucket];
            pos++;
            while (temp->getNext() != nullptr)
            {
                temp = temp->getNext();
                pos++;
            }
            temp->setNext(symbol);
        }
        return true;
    }

    void print(ostream &out)
    {
        out << "ScopeTable # " << uid << "\n";
        for (int i = 0; i < total_buckets; i++)
        {
            if (symbol_list[i] != nullptr)
            {
                out << i << " --> ";
                symbolInfo *temp = symbol_list[i];
                while (temp != nullptr)
                {
                    out << "< " << temp->getName() << " : " << temp->getType() << " >";
                    temp = temp->getNext();
                }
                out << "\n";
            }
        }
    }
};

class symbolTable
{
private:
    scopeTable *curr_scope;
    int bucket_num;

public:
    symbolTable(int bucket_num, ostream &out)
    {
        this->bucket_num = bucket_num;
        curr_scope = new scopeTable("1", bucket_num, nullptr);
    }

    ~symbolTable()
    {
        while (curr_scope != nullptr)
        {
            scopeTable *temp = curr_scope;
            curr_scope = curr_scope->getParent_scope();
            delete temp;
        }
    }

    bool can_exit_scope()
    {
        return (curr_scope != nullptr && curr_scope->getParent_scope() != nullptr);
    }

    void enter_scope(ostream &out)
    {
        scopeTable *parent = curr_scope;
        string newID = parent->getUID() + "." + to_string(parent->nextChild());
        curr_scope = new scopeTable(newID, bucket_num, parent);
    }

    void exit_scope(ostream &out)
    {
        if (!can_exit_scope())
            return;
        scopeTable *temp = curr_scope;
        curr_scope = curr_scope->getParent_scope();
        delete temp;
    }

    void Insert(string name, string type, ostream &out)
    {
        symbolInfo *symbol = new symbolInfo(name, type);
        if (!curr_scope->Insert(symbol, out))
        {
            delete symbol;
        }
        else
        {
            print_all(out);
            out << "\n";
        }
    }

    void print_all(ostream &out)
    {
        scopeTable *temp = curr_scope;
        while (temp != nullptr)
        {
            temp->print(out);
            temp = temp->getParent_scope();
        }
    }
};

// command line:
// flex 2205063.l
// g++ lex.yy.c -o lexer