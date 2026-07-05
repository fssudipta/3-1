#include <bits/stdc++.h>
using namespace std;

unsigned int SDBMHash(string str, int total_bucket)
{
    unsigned int hash = 0;
    unsigned int i = 0;
    unsigned int len = str.length();

    for (i = 0; i < len; i++)
    {
        hash = ((str[i]) + (hash << 6) + (hash << 16) - hash)%total_bucket;
    }

    return hash;
}

class symbolInfo
{
    string name;
    string type;
    symbolInfo *next;

public:
    symbolInfo() {}
    symbolInfo(string name, string type)
    {
        this->name = name;
        this->type = type;
        this->next = NULL;
    }
    void setName(string name) { this->name = name; }
    string getName() { return name; }
    void setType(string type) { this->type = type; }
    string getType() { return type; }
    void setNext(symbolInfo *next) { this->next = next; }
    symbolInfo *getNext() { return next; }
    string getFormattedType()
    {
        stringstream ss(type);
        string kind;
        ss >> kind;
        if (kind == "FUNCTION")
        {
            string ret, arg, params = "";
            ss >> ret;
            bool first = true;
            while (ss >> arg)
            {
                if (!first)
                    params += ",";
                params += arg;
                first = false;
            }
            return "FUNCTION," + ret + "<==" + params + ")";
        }
        else if (kind == "STRUCT" || kind == "UNION")
        {
            string mType, mName, members = "";
            bool first = true;
            while (ss >> mType >> mName)
            {
                if (!first)
                    members += ",";
                members += "(" + mType + "," + mName + ")";
                first = false;
            }
            return kind + ",{" + members + "}";
        }
        return type;
    }
};

class scopeTable
{
private:
    int uid;
    int total_buckets;
    symbolInfo **symbol_list;
    scopeTable *parent_scope;

public:
    scopeTable(int uid, int total_buckets, scopeTable *parent_scope)
    {
        this->uid = uid;
        this->total_buckets = total_buckets;
        this->parent_scope = nullptr;
        symbol_list = new symbolInfo *[total_buckets];
        for (int i = 0; i < total_buckets; i++)
        {
            symbol_list[i] = nullptr;
        }
        cout << "\tScopeTable# " << uid << " created\n";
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
        cout << "\t ScopeTable# " << uid << "removed\n";
    }
    scopeTable *getParent_scope() { return parent_scope; }
    int getUID() { return uid; }
    symbolInfo *look_up(string name, bool print_found)
    {
        int bucket = SDBMHash(name, total_buckets);
        symbolInfo *temp = symbol_list[bucket];
        int pos = 1;
        while (temp != nullptr)
        {
            if (temp->getName() == name)
            {
                if (print_found)
                {
                    cout << "\t '" << name << "' found in ScopeTable# " << uid << " at position " << bucket + 1 << ", " << pos << "\n";
                }
                return temp;
            }
            pos++;
            temp = temp->getNext();
        }
        return nullptr;
    }
    bool Insert(symbolInfo *symbol)
    {
        if (look_up(symbol->getName(), false) != nullptr)
        {
            cout << "\t" << symbol->getName() << "' already exists in the current ScopeTable\n";
            return false;
        }
        int bucket = SDBMHash(symbol->getName(), total_buckets);
        int pos = 1;
        if (symbol_list[bucket] == nullptr)
            symbol_list[bucket] = symbol;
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
        cout << "\tInserted in ScopeTable# " << uid << " at position " << bucket + 1 << ", " << pos << symbol->getName()<< "\n";
        return true;
    }
    bool Delete(string name)
    {
        if (look_up(name, false) == nullptr)
        {
            cout << "\tNot found in the current ScopeTable\n";
            return false;
        }
        int bucket = SDBMHash(name,total_buckets);
        int pos = 1;
        symbolInfo *temp = symbol_list[bucket];
        symbolInfo *prev = nullptr;
        while (temp != nullptr)
        {
            if (temp->getName() == name)
            {
                if (prev == nullptr)
                    symbol_list[bucket] = temp->getNext();
                else
                    prev->setNext(temp->getNext());
                cout << "\tDeleted '" << name << "' from ScopeTable# " << uid << " at position " << bucket + 1 << ", " << pos << "\n";
                delete temp;
                return true;
            }
            pos++;
            prev = temp;
            temp = temp->getNext();
        }
        return false;
    }
    void print(string indent)
    {
        cout << indent << "ScopeTable# " << uid << "\n";
        for (int i = 0; i < total_buckets; i++)
        {
            cout << indent << (i + 1) << "-->";
            symbolInfo *temp = symbol_list[i];
            while (temp != nullptr)
            {
                cout << "<" << temp->getName() << "," << temp->getFormattedType() << ">";
                temp = temp->getNext();
            }
            cout << "\n";
        }
    }
};

class symbolTable
{
private:
    scopeTable *curr_scope;
    int bucket_num;
    int total_scope;

public:
    symbolTable(int bucket_num)
    {
        this->bucket_num = bucket_num;
        this->total_scope = 1;
        curr_scope = new scopeTable(1, bucket_num, nullptr);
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
    void enter_scope()
    {
        total_scope++;
        curr_scope = new scopeTable(total_scope, bucket_num, curr_scope);
    }
    void exit_scope()
    {
        if (curr_scope == nullptr || curr_scope->getParent_scope() == nullptr)
            return;
        scopeTable *temp = curr_scope;
        curr_scope = curr_scope->getParent_scope();
        delete temp;
    }
    void LookUp(string name)
    {
        scopeTable *temp = curr_scope;
        while (temp != nullptr)
        {
            if (temp->look_up(name, true) != nullptr)
                return;
            temp = temp->getParent_scope();
        }
        cout << "\t'" << name << "' not found in any of the ScopeTables\n";
    }
    void Insert(string name, string type)
    {
        symbolInfo *symbol = new symbolInfo(name, type);
        if (!curr_scope->Insert(symbol))
            delete symbol;
    }
    void Remove(string name)
    {
        curr_scope->Delete(name);
    }
    void print_current()
    {
        if (curr_scope != nullptr)
            curr_scope->print("\t");
    }
    void print_all()
    {
        scopeTable *temp = curr_scope;
        string indent = "\t";
        while (temp != nullptr)
        {
            temp->print(indent);
            temp = temp->getParent_scope();
            indent += "\t";
        }
    }
};

void handleInsert(stringstream &ss, symbolTable &st)
{
    string name, type, token;
    if (!(ss >> name >> type))
    {
        cout << "\tNumber of parameters mismatch for the command I\n";
        return;
    }
    while (ss >> token)
        type += " " + token;
    st.Insert(name, type);
}

void handleLookup(stringstream &ss, symbolTable &st)
{
    string name, extra;
    if (!(ss >> name) || (ss >> extra))
    {
        cout << "\tNumber of parameters mismatch for the command L\n";
    }
    else
    {
        st.LookUp(name);
    }
}

void handleDelete(stringstream &ss, symbolTable &st)
{
    string name, extra;
    if (!(ss >> name) || (ss >> extra))
    {
        cout << "\tNumber of parameters mismatch for the command D\n";
    }
    else
    {
        st.Remove(name);
    }
}

void handlePrint(stringstream &ss, symbolTable &st)
{
    char ptype;
    string extra;
    if (!(ss >> ptype) || (ss >> extra))
    {
        cout << "\tNumber of parameters mismatch for the command P\n";
    }
    else if (ptype == 'C')
    {
        st.print_current();
    }
    else if (ptype == 'A')
    {
        st.print_all();
    }
}

int main()
{
    int bucket_num;
    if (!(cin >> bucket_num))
        return 0;

    symbolTable st(bucket_num);
    string line;
    getline(cin, line); 
    int cmd = 1;

    while (getline(cin, line))
    {
        if (line.empty())
            continue;
        stringstream ss(line);
        string op;
        if (!(ss >> op))
            continue;

        cout << "Cmd " << cmd++ << ": " << line << "\n";

        if (op == "I")
            handleInsert(ss, st);
        else if (op == "L")
            handleLookup(ss, st);
        else if (op == "D")
            handleDelete(ss, st);
        else if (op == "P")
            handlePrint(ss, st);
        else if (op == "S")
            st.enter_scope();
        else if (op == "E")
            st.exit_scope();
        else if (op == "Q")
            break;
    }
    return 0;
}