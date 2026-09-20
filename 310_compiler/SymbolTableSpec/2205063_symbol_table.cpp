#include <bits/stdc++.h>
using namespace std;

unsigned int SDBMHash(string str, int total_bucket)
{
    unsigned int hash = 0;
    unsigned int i = 0;
    unsigned int len = str.length();

    for (i = 0; i < len; i++)
    {
        hash = ((str[i]) + (hash << 6) + (hash << 16) - hash) % total_bucket;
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
            return "FUNCTION," + ret + "<==(" + params + ")";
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
    int child_count; // tracks children created by scopetable

public:
    scopeTable(int uid, int total_buckets, scopeTable *parent_scope)
    {
        this->uid = uid;
        this->total_buckets = total_buckets;
        this->parent_scope = parent_scope;
        symbol_list = new symbolInfo *[total_buckets];
        for (int i = 0; i < total_buckets; i++)
        {
            symbol_list[i] = nullptr;
        }
        this->child_count = 0; // new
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
    int getUID() { return uid; }
    void setParent_scope(scopeTable *p) { parent_scope = p; }
    int getChildCount() { return child_count; }
    void incrementChildCount() { child_count++; }

    symbolInfo *look_up(string name, bool print_found, ostream &out)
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
                    out << "\t'" << name << "' found in ScopeTable# " << uid << " at position " << bucket + 1 << ", " << pos << "\n";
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
        if (look_up(symbol->getName(), false, out) != nullptr)
        {
            out << "\t'" << symbol->getName() << "' already exists in the current ScopeTable\n";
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
        out << "\tInserted in ScopeTable# " << uid << " at position " << bucket + 1 << ", " << pos << "\n";
        return true;
    }

    bool Delete(string name, ostream &out)
    {
        if (look_up(name, false, out) == nullptr)
        {
            out << "\tNot found in the current ScopeTable\n";
            return false;
        }
        int bucket = SDBMHash(name, total_buckets);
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
                out << "\tDeleted '" << name << "' from ScopeTable# " << uid << " at position " << bucket + 1 << ", " << pos << "\n";
                delete temp;
                return true;
            }
            pos++;
            prev = temp;
            temp = temp->getNext();
        }
        return false;
    }

    // extra
    bool Rename(string oldName, string newName, ostream &out)
    {
        symbolInfo *old = look_up(oldName, false, out);
        if (old == nullptr)
            return false;
        string type = old->getType();
        Delete(oldName, out);
        Insert(new symbolInfo(newName, type), out);
        return true;
    }

    // xtra
    void merge(scopeTable *other, ostream &out)
    {
        symbolInfo **table = other->getSymbolList();
        for (int i = 0; i < other->bucketCounts(); i++)
        {
            symbolInfo *temp = table[i];
            while (temp)
            {
                symbolInfo *copy = new symbolInfo(temp->getName(), temp->getType());
                if (!Insert(copy, out))
                    delete copy;
                temp = temp->getNext();
            }
        }
    }

    // extra
    void reverseBucket(int bucket)
    {
        bucket--;
        symbolInfo *prev = nullptr;
        symbolInfo *curr = symbol_list[bucket];
        while (curr)
        {
            symbolInfo *next = curr->getNext();
            curr->setNext(prev);
            prev = curr;
            curr = next;
        }
        symbol_list[bucket] = prev;
    }

    // xtra
    int CountSymbols()
    {
        int cnt = 0;
        for (int i = 0; i < total_buckets; i++)
        {
            symbolInfo *curr = symbol_list[i];
            while (curr)
            {
                cnt++;
                curr = curr->getNext();
            }
        }
        return cnt;
    }

    // extra
    bool updateName(string oldname, string newname, ostream &out)
    {
        symbolInfo *old = look_up(oldname, false, out);
        if (old == nullptr)
            return false;
        string type = old->getType();
        Delete(oldname, out);
        Insert(new symbolInfo(newname, type), out);
        return true;
    }

    // extra
    void reverseHashTable()
    {
        int l = 0;
        int r = total_buckets - 1;
        while (l < r)
        {
            swap(symbol_list[l], symbol_list[r]);
            l++, r--;
        }
    }

    // extra
    void swapbucket(int a, int b)
    {
        a--, b--;
        if (a < 0 || b < 0 || a >= total_buckets || b >= total_buckets)
            return;
        symbolInfo *temp = symbol_list[a];
        symbol_list[a] = symbol_list[b];
        symbol_list[b] = temp;
        delete temp;
    }
    // extra
    void deletealt(int bucket)
    {
        bucket--;
        symbolInfo *temp = symbol_list[bucket];
        while (temp && temp->getNext())
        {
            symbolInfo *del = temp = temp->getNext();
            temp->setNext(del->getNext());
            delete del;
            temp = temp->getNext();
        }
    }
    // extra
    void rehash(int new_bucket)
    {
        symbolInfo **new_table = new symbolInfo *[new_bucket];
        for (int i = 0; i < new_bucket; i++)
            new_table[i] == nullptr;
        for (int i = 0; i < total_buckets; i++)
        {
            symbolInfo *curr = symbol_list[i];
            while (curr != nullptr)
            {
                symbolInfo *next = curr->getNext();
                curr->setNext(nullptr);
                int buck = SDBMHash(curr->getName(), new_bucket);
                if (new_table[buck] == nullptr)
                    new_table[buck] == curr;
                else
                {
                    symbolInfo *temp = new_table[buck];
                    while (temp->getNext() != nullptr)
                        temp = temp->getNext();
                    temp->setNext(curr);
                }
                curr = next;
            }
        }
        delete[] symbol_list;
        symbol_list = new_table;
        total_buckets = new_bucket;
    }

    // extra
    void deleteStartingWith(char ch)
    {
        for (int i = 0; i < total_buckets; i++)
        {
            symbolInfo *temp = symbol_list[i];
            symbolInfo *prev = nullptr;
            while (temp)
            {
                if (temp->getName()[0] == ch)
                {
                    symbolInfo *del = temp;
                    if (prev == nullptr)
                        symbol_list[i] = temp->getNext();
                    else
                        prev->setNext(temp->getNext());
                    temp = temp->getNext();
                    delete del;
                }
                else
                {
                    prev = temp;
                    temp = temp->getNext();
                }
            }
        }
    }

    // extra
    void printFuncs()
    {
        for (int i = 0; i < total_buckets; i++)
        {
            symbolInfo *temp = symbol_list[i];
            while (temp)
            {
                if (temp->getType().find("FUNCTION") == 0)
                {
                    cout << temp->getName() << " " << temp->getFormattedType() << endl;
                }
                temp = temp->getNext();
            }
        }
    }

    // xtra
    void printSorted()
    {
        vector<symbolInfo *> v;
        for (int i = 0; i < total_buckets; i++)
        {
            symbolInfo *temp = symbol_list[i];
            while (temp)
            {
                v.push_back(temp);
                temp = temp->getNext();
            }
        }
        sort(v.begin(), v.end(),
             [](symbolInfo *a, symbolInfo *b)
             {
                 return a->getName() < b->getName();
             });
        for (auto x : v)
            cout << "<" << x->getName() << "," << x->getType() << ">\n";
    }
    // xtra
    bool Update(string name, string ntype)
    {
        symbolInfo *temp = look_up(name, false, cout);
        if (temp == nullptr)
            return false;
        temp->setType(ntype);
        return true;
    }

    // extra
    bool isBucketEmpty(int bucket)
    {
        bucket--;
        if (bucket-- || bucket >= total_buckets)
            return false;
        return symbol_list[bucket] == nullptr;
    }

    // extra
    int collisionCount()
    {
        int collision = 0;
        for (int i = 0; i < total_buckets; i++)
        {
            int len = 0;
            symbolInfo *temp = symbol_list[i];
            while (temp)
            {
                len++;
                temp = temp->getNext();
            }
            if (len > 1)
                collision += len - 1;
        }
        return collision;
    }

    // extra
    void deletebucket(int bucket)
    {
        bucket--;
        if (bucket < 0 || bucket >= total_buckets)
            return;
        symbolInfo *temp = symbol_list[bucket];
        while (temp)
        {
            symbolInfo *next = temp->getNext();
            delete temp;
            temp = next;
        }
        symbol_list[bucket] = nullptr;
    }

    // extra
    scopeTable *clone()
    {
        scopeTable *copy = new scopeTable(uid, total_buckets, parent_scope);
        for (int i = 0; i < total_buckets; i++)
        {
            symbolInfo *temp = symbol_list[i];
            while (temp)
            {
                copy->Insert(new symbolInfo(temp->getName(), temp->getType()), cout);
                temp = temp->getNext();
            }
        }
        return copy;
    }

    // extra: delete all symbols of a particular type
    void deletebytype(string type)
    {
        for (int i = 0; i < total_buckets; i++)
        {
            symbolInfo *temp = symbol_list[i];
            symbolInfo *prev = nullptr;
            while (temp)
            {
                if (temp->getType() == type)
                {
                    if (prev == nullptr)
                        symbol_list[i] = temp->getNext();
                    else
                        prev->setNext(temp->getNext());
                    symbolInfo *del = temp;
                    temp = temp->getNext();
                    delete del;
                }
                else
                {
                    prev = temp;
                    temp = temp->getNext();
                }
            }
        }
    }

    // xtra
    void printBucketlen()
    {
        for (int i = 0; i < total_buckets; i++)
        {
            int len = 0;
            symbolInfo *temp = symbol_list[i];
            while (temp)
            {
                len++;
                temp = temp->getNext();
            }
            cout << "bucket " << i + 1 << ": " << len << endl;
        }
    }

    // xtra
    int longestChain()
    {
        int mx = 0;
        for (int i = 0; i < total_buckets; i++)
        {
            int len = 0;
            symbolInfo *temp = symbol_list[i];
            while (temp)
            {
                len++;
                temp = temp->getNext();
            }
            mx = max(mx, len);
        }
        return mx;
    }

    void print(string indent, ostream &out)
    {
        out << indent << "ScopeTable# " << uid << "\n";
        for (int i = 0; i < total_buckets; i++)
        {
            out << indent << (i + 1) << "--> ";
            symbolInfo *temp = symbol_list[i];
            while (temp != nullptr)
            {
                out << "<" << temp->getName() << "," << temp->getFormattedType() << "> ";
                temp = temp->getNext();
            }
            out << "\n";
        }
    }
    // extra
    symbolInfo **getSymbolList()
    {
        return symbol_list;
    }
    // extra
    int bucketCounts()
    {
        return total_buckets;
    }
};

class symbolTable
{
private:
    scopeTable *curr_scope;
    int bucket_num;
    int total_scope;

public:
    symbolTable(int bucket_num, ostream &out)
    {
        this->bucket_num = bucket_num;
        this->total_scope = 1;
        out << "\tScopeTable# 1 created\n";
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

    bool can_exit_scope()
    {
        return (curr_scope != nullptr && curr_scope->getParent_scope() != nullptr);
    }

    void enter_scope(ostream &out)
    {
        total_scope++;
        out << "\tScopeTable# " << total_scope << " created\n";
        curr_scope = new scopeTable(total_scope, bucket_num, curr_scope);
    }
    void exit_scope(ostream &out)
    {
        if (!can_exit_scope())
            return;
        scopeTable *temp = curr_scope;
        out << "\tScopeTable# " << temp->getUID() << " removed\n";
        curr_scope = curr_scope->getParent_scope();
        delete temp;
    }

    void merge_scope(ostream &out)
    {
        if (!can_exit_scope())
            return;
        scopeTable *parent = curr_scope->getParent_scope();
        symbolInfo **table = curr_scope->getSymbolList();
        for (int i = 0; i < curr_scope->bucketCounts(); i++)
        {
            symbolInfo *curr = table[i];
            while (curr != nullptr)
            {
                if (parent->look_up(curr->getName(), false, out) != nullptr)
                {
                    out << "\tmerge under process is impawssible due to conflict of " << curr->getName() << "\n";
                    return;
                }
                curr = curr->getNext();
            }
        }
        for (int i = 0; i < curr_scope->bucketCounts(); i++)
        {
            symbolInfo *curr = table[i];
            while (curr != nullptr)
            {
                symbolInfo *next = curr->getNext();
                curr->setNext(nullptr);
                parent->Insert(curr, out);
                curr = next;
            }
            table[i] = nullptr;
        }
        scopeTable *temp = curr_scope;
        curr_scope = parent;
        delete temp;
    }
    // modified
    void exitttscope(ostream &out)
    {
        if (can_exit_scope())
            return;
        scopeTable *temp = curr_scope;
        scopeTable *parent = curr_scope->getParent_scope();
        symbolInfo **table = temp->getSymbolList();
        for (int i = 0; i < temp->bucketCounts(); i++)
        {
            symbolInfo *curr = table[i];
            while (curr != nullptr)
            {
                symbolInfo *copy = new symbolInfo(curr->getName(), curr->getType());
                if (!parent->Insert(copy, out))
                    delete copy;
                curr = curr->getNext();
            }
        }
        out << "\t ScopeTable# " << temp->getUID() << " removed\n";
        curr_scope = parent;
        delete temp;
    }

    void LookUp(string name, ostream &out)
    {
        scopeTable *temp = curr_scope;
        while (temp != nullptr)
        {
            if (temp->look_up(name, true, out) != nullptr)
                return;
            temp = temp->getParent_scope();
        }
        out << "\t'" << name << "' not found in any of the ScopeTables\n";
    }
    // search only in parent scope
    void LookUpParent(string name, ostream &out)
    {
        scopeTable *temp = curr_scope->getParent_scope();
        while (temp)
        {
            if (temp->look_up(name, true, out))
                return;
            temp = temp->getParent_scope();
        }
        out << "not found/n";
    }

    void Insert(string name, string type, ostream &out)
    {
        symbolInfo *symbol = new symbolInfo(name, type);
        if (!curr_scope->Insert(symbol, out))
            delete symbol;
    }
    void Remove(string name, ostream &out)
    {
        curr_scope->Delete(name, out);
    }
    // xtra
    void Update(string name, string type, ostream &out)
    {
        if (curr_scope->Update(name, type))
            out << "update successfully\n";
        else
            out << "symbol not found\n";
    }

    void print_current(ostream &out)
    {
        if (curr_scope != nullptr)
            curr_scope->print("\t", out);
    }
    void print_all(ostream &out)
    {
        scopeTable *temp = curr_scope;
        string indent = "\t";
        while (temp != nullptr)
        {
            temp->print(indent, out);
            temp = temp->getParent_scope();
            indent += "\t";
        }
    }
    void quit_clean(ostream &out)
    {
        while (curr_scope != nullptr)
        {
            out << "\tScopeTable# " << curr_scope->getUID() << " removed\n";
            scopeTable *temp = curr_scope;
            curr_scope = curr_scope->getParent_scope();
            delete temp;
        }
    }
};

// cmd handlers
void handleInsert(stringstream &ss, symbolTable &st, ostream &out)
{
    string name, type, token;
    if (!(ss >> name >> type))
    {
        out << "\tNumber of parameters mismatch for the command I\n";
        return;
    }
    while (ss >> token)
        type += " " + token;
    st.Insert(name, type, out);
}

void handleLookup(stringstream &ss, symbolTable &st, ostream &out)
{
    string name, extra;
    if (!(ss >> name) || (ss >> extra))
    {
        out << "\tNumber of parameters mismatch for the command L\n";
    }
    else
    {
        st.LookUp(name, out);
    }
}

void handleDelete(stringstream &ss, symbolTable &st, ostream &out)
{
    string name, extra;
    if (!(ss >> name) || (ss >> extra))
    {
        out << "\tNumber of parameters mismatch for the command D\n";
    }
    else
    {
        st.Remove(name, out);
    }
}

void handlePrint(stringstream &ss, symbolTable &st, ostream &out)
{
    char ptype;
    ss >> ptype;
    if (ptype == 'C')
        st.print_current(out);
    else if (ptype == 'A')
        st.print_all(out);
}

void trimTrailingWhitespace(string &str)
{
    while (!str.empty() && (str.back() == ' ' || str.back() == '\t' || str.back() == '\r' || str.back() == '\n'))
    {
        str.pop_back();
    }
}

// processor work
void processStream(istream &in, ostream &out)
{
    int bucket_num;
    if (!(in >> bucket_num))
        return;

    symbolTable st(bucket_num, out);
    string line;
    getline(in, line);
    int cmd = 1;

    while (getline(in, line))
    {
        trimTrailingWhitespace(line); // i think this should be modified later
        if (line.empty())
            continue;

        stringstream ss(line);
        string op;
        if (!(ss >> op))
            continue;

        if (op != "I" && op != "L" && op != "D" && op != "P" && op != "S" && op != "E" && op != "Q")
        {
            continue;
        }

        if (op == "P")
        {
            char ptype;
            if (!(ss >> ptype) || (ptype != 'C' && ptype != 'A'))
            {
                continue;
            }
            ss.clear();
            ss.str(line);
            string dummy;
            ss >> dummy;
        }

        if (op == "E" && !st.can_exit_scope())
        {
            continue;
        }

        out << "Cmd " << cmd++ << ": " << line << "\n";

        if (op == "I")
            handleInsert(ss, st, out);
        else if (op == "L")
            handleLookup(ss, st, out);
        else if (op == "D")
            handleDelete(ss, st, out);
        else if (op == "P")
            handlePrint(ss, st, out);
        else if (op == "S")
            st.enter_scope(out);
        else if (op == "E")
            st.exit_scope(out);
        else if (op == "Q")
        {
            st.quit_clean(out);
            break;
        }
    }
}

int main(int argc, char *argv[])
{
    if (argc < 3)
    {
        cerr << "Usage: " << argv[0] << " <input_file> <output_file>\n";
        return 1;
    }

    ifstream infile(argv[1]);
    ofstream outfile(argv[2]);

    if (!infile.is_open() || !outfile.is_open())
    {
        cerr << "Error opening file paths.\n";
        return 1;
    }

    processStream(infile, outfile);
    return 0;
}