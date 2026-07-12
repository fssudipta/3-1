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
    string uid;
    int total_buckets;
    symbolInfo **symbol_list;
    scopeTable *parent_scope;
    int child_count;

public:
    scopeTable(string uid, int total_buckets, scopeTable *parent_scope)
    {
        this->uid = uid;
        this->total_buckets = total_buckets;
        this->parent_scope = parent_scope;
        this->child_count = 0;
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

    void print(ostream &out)
    {
        out << "ScopeTable# " << uid << "\n";
        for (int i = 0; i < total_buckets; i++)
        {
            out << (i + 1) << "--> ";
            symbolInfo *temp = symbol_list[i];
            while (temp != nullptr)
            {
                out << "<" << temp->getName() << "," << temp->getFormattedType() << "> ";
                temp = temp->getNext();
            }
            out << "\n";
        }
    }

    symbolInfo **getSymbolList() { return symbol_list; }
    int bucketCounts() { return total_buckets; }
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
        out << "ScopeTable# 1 created\n";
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
        curr_scope->incrementChildCount();
        string new_uid = curr_scope->getUID() + "." + to_string(curr_scope->getChildCount());
        out << "ScopeTable# " << new_uid << " created\n";
        curr_scope = new scopeTable(new_uid, bucket_num, curr_scope);
    }

    void exit_scope(ostream &out)
    {
        if (!can_exit_scope())
            return;
        scopeTable *temp = curr_scope;
        out << "ScopeTable# " << temp->getUID() << " removed\n";
        curr_scope = curr_scope->getParent_scope();
        delete temp;
    }

    void merge_scope(ostream &out)
    {
        if (!can_exit_scope())
            return;

        scopeTable *parent = curr_scope->getParent_scope();
        symbolInfo **table = curr_scope->getSymbolList();

        // Check for collisions before performing actions
        for (int i = 0; i < curr_scope->bucketCounts(); i++)
        {
            symbolInfo *curr = table[i];
            while (curr != nullptr)
            {
                if (parent->look_up(curr->getName(), false, out) != nullptr)
                {
                    out << "Merge failed: '" << curr->getName() << "' already exists in parent ScopeTable\n";
                    return;
                }
                curr = curr->getNext();
            }
        }

        // Complete the merge
        string current_id = curr_scope->getUID();
        string parent_id = parent->getUID();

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

        out << "ScopeTable# " << current_id << " merged with ScopeTable# " << parent_id << "\n";
        
        scopeTable *temp = curr_scope;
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

    void print_current(ostream &out)
    {
        if (curr_scope != nullptr)
            curr_scope->print(out);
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

    void quit_clean(ostream &out)
    {
        while (curr_scope != nullptr)
        {
            out << "ScopeTable# " << curr_scope->getUID() << " removed\n";
            scopeTable *temp = curr_scope;
            curr_scope = curr_scope->getParent_scope();
            delete temp;
        }
    }
};

void handleInsert(stringstream &ss, symbolTable &st, ostream &out)
{
    string name, type, token;
    if (!(ss >> name >> type))
        return;
    while (ss >> token)
        type += " " + token;
    st.Insert(name, type, out);
}

void handleLookup(stringstream &ss, symbolTable &st, ostream &out)
{
    string name;
    if (ss >> name)
        st.LookUp(name, out);
}

void handleDelete(stringstream &ss, symbolTable &st, ostream &out)
{
    string name;
    if (ss >> name)
        st.Remove(name, out);
}

void handlePrint(stringstream &ss, symbolTable &st, ostream &out)
{
    char ptype;
    if (ss >> ptype)
    {
        if (ptype == 'C')
            st.print_current(out);
        else if (ptype == 'A')
            st.print_all(out);
    }
}

void trimTrailingWhitespace(string &str)
{
    while (!str.empty() && (str.back() == ' ' || str.back() == '\t' || str.back() == '\r' || str.back() == '\n'))
    {
        str.pop_back();
    }
}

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
        trimTrailingWhitespace(line);
        if (line.empty())
            continue;

        stringstream ss(line);
        string op;
        if (!(ss >> op))
            continue;

        if (op != "I" && op != "L" && op != "D" && op != "P" && op != "S" && op != "E" && op != "M" && op != "Q")
            continue;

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
        else if (op == "M")
            st.merge_scope(out);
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