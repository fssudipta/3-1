#include "CodeGenVisitor.h"
using namespace std;

static string tr(const string &s)
{
    size_t a = s.find_first_not_of(" \t\r\n");
    if (a == string::npos)
        return "";
    size_t b = s.find_last_not_of(" \t\r\n");
    return s.substr(a, b - a + 1);
}

static bool isReg(const string &s) { return s == "EAX" || s == "EBX" || s == "ECX" || s == "EDX" || s == "ESI" || s == "EDI"; }

static bool isLabelLine(const string &t) { return t.size() > 1 && t.back() == ':' && (isalpha((unsigned char)t[0]) || t[0] == '_'); }

static bool isNum(const string &s)
{
    if (s.empty())
        return false;
    size_t k = (s[0] == '-') ? 1 : 0;
    for (; k < s.size(); k++)
        if (!isdigit((unsigned char)s[k]))
            return false;
    return true;
}

static bool mov(const string &t, string &a, string &b)
{
    if (t.rfind("MOV ", 0) != 0)
        return false;
    size_t c = t.find(',');
    if (c == string::npos)
        return false;
    a = tr(t.substr(4, c - 4));
    b = tr(t.substr(c + 1));
    return true;
}

void optimizeFile(const string &in, const string &out)
{
    ifstream f(in);
    ofstream o(out);
    vector<string> L;
    string s;
    while (getline(f, s))
        L.push_back(s);
    int n = L.size();
    vector<bool> dead(n, false);
    map<int, vector<string>> repl;

    // jump-target reference counts (for safe label removal)
    map<string, int> refs;
    for (int i = 0; i < n; i++)
    {
        string t = tr(L[i]);
        size_t sp = t.find(' ');
        if (sp == string::npos)
            continue;
        if (t[0] == 'J')
            refs[tr(t.substr(sp + 1))]++;
    }

    for (int i = 0; i < n; i++)
    {
        string a = tr(L[i]);
        if (a.empty() || a[0] == ';')
            continue;

        // Pattern: ADD/SUB 0
        if (a.rfind("ADD ", 0) == 0 || a.rfind("SUB ", 0) == 0)
        {
            size_t c = a.find_last_of(',');
            if (c != string::npos && tr(a.substr(c + 1)) == "0")
            {
                dead[i] = true;
                continue;
            }
        }

        string a1, b1;
        // --- constant-right windows (the idiom YOUR generator emits) ---
        if (mov(a, a1, b1) && a1 == "EAX" && isNum(b1) && i + 4 < n)
        {
            string l1 = tr(L[i + 1]), l2 = tr(L[i + 2]), l3 = tr(L[i + 3]), l4 = tr(L[i + 4]);
            string a2, b2;
            if (l1 == "PUSH EAX" && mov(l2, a2, b2) && a2 == "EAX" && l3 == "POP EBX")
            {
                // MOV EAX,c; PUSH EAX; MOV EAX,X; POP EBX; ADD/SUB EAX,EBX
                if (l4 == "ADD EAX, EBX" || l4 == "SUB EAX, EBX")
                {
                    string op = (l4[0] == 'A') ? "ADD" : "SUB";
                    vector<string> r;
                    r.push_back("MOV EAX, " + b2);
                    if (b1 != "0")
                        r.push_back(op + " EAX, " + b1); // +0/-0 hnadler
                    for (int k = i; k < i + 5; k++)
                        dead[k] = true;
                    repl[i] = r;
                    i += 4;
                    continue;
                }
                // MOV EAX,c; PUSH EAX; MOV EAX,X; POP EBX; MUL EBX
                if (l4 == "MUL EBX")
                {
                    vector<string> r;
                    r.push_back("MOV EAX, " + b2);
                    if (b1 != "1")
                    {
                        r.push_back("MOV EBX, " + b1);
                        r.push_back("MUL EBX");
                    } // *1 vanishes
                    for (int k = i; k < i + 5; k++)
                        dead[k] = true;
                    repl[i] = r;
                    i += 4;
                    continue;
                }
            }
            // MOV EAX,c; PUSH EAX; MOV EAX,X; POP EBX; XOR EDX,EDX; DIV EBX
            if (l1 == "PUSH EAX" && mov(l2, a2, b2) && a2 == "EAX" && l3 == "POP EBX" &&
                l4 == "XOR EDX, EDX" && i + 5 < n && tr(L[i + 5]) == "DIV EBX")
            {
                vector<string> r = {"MOV EAX, " + b2, "MOV EBX, " + b1, "XOR EDX, EDX", "DIV EBX"};
                for (int k = i; k < i + 6; k++)
                    dead[k] = true;
                repl[i] = r;
                i += 5;
                continue;
            }
        }

        if (i + 1 >= n)
            continue;
        string b = tr(L[i + 1]);
        if (b.empty() || b[0] == ';')
            continue;
        // Pattern 1: PUSH r / POP r
        if (a.rfind("PUSH ", 0) == 0 && b.rfind("POP ", 0) == 0)
        {
            string ra = tr(a.substr(5)), rb = tr(b.substr(4));
            if (isReg(ra) && ra == rb)
            {
                dead[i] = dead[i + 1] = true;
                i++;
                continue;
            }
        }
        string a2, b2;
        // Pattern 3: MOV A,B / MOV B,A
        if (mov(a, a1, b1) && mov(b, a2, b2) && a1 == b2 && b1 == a2)
        {
            dead[i + 1] = true;
            i++;
            continue;
        }
        // Pattern 4: MOV r,1 / MUL r
        if (mov(a, a1, b1) && b1 == "1" && isReg(a1) && b == "MUL " + a1)
        {
            dead[i] = dead[i + 1] = true;
            i++;
            continue;
        }
    }

    // consecutive labels: drop first only if unreferenced
    for (int i = 0; i + 1 < n; i++)
    {
        string a = tr(L[i]), b = tr(L[i + 1]);
        if (isLabelLine(a) && isLabelLine(b) && refs[a.substr(0, a.size() - 1)] == 0)
            dead[i] = true;
    }

    for (int i = 0; i < n; i++)
    {
        if (repl.count(i))
        {
            for (auto &r : repl[i])
                o << "\t" << r << "\n";
            continue;
        }
        o << (dead[i] ? "; " : "") << L[i] << "\n";
    }
}