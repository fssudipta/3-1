#include "MyVisitor.h"
#include <bits/stdc++.h>

using namespace std;

// global flag to track if we're currently visitng a func def
static bool g_inFuncDefinition = false;

MyVisitor::MyVisitor(ofstream &log, ofstream &err, int buckets)
    : logFile(log), errorFile(err), symbolTable(buckets),
      errorCount(0), totalLines(0), skipNextCompoundScope(false) {}

// BRACKETS, WORDS, STRINGS er formatter
static string canonicalizeText(const string &input)
{
    string out;
    bool pendingSpace = false;
    int parenDepth = 0;
    bool inString = false;
    bool escaped = false;

    auto trimTrailingSpace = [&]()
    {
        while (!out.empty() && (out.back() == ' ' || out.back() == '\t'))
            out.pop_back();
    };

    // last char in this a newline?
    auto lastIsNewline = [&]()
    {
        return !out.empty() && out.back() == '\n';
    };

    for (size_t i = 0; i < input.size();)
    {
        char c = input[i];
        // ignore carriage return
        if (c == '\r')
        {
            ++i;
            continue;
        }

        // handle string literals
        if (inString)
        {
            out += c;
            if (escaped)
                escaped = false;
            else if (c == '\\')
                escaped = true;
            else if (c == '"')
                inString = false;
            ++i;
            continue;
        }

        // start of a string literal
        if (c == '"')
        {
            if (pendingSpace && !out.empty() && !lastIsNewline())
                out += ' ';
            pendingSpace = false;
            out += c;
            inString = true;
            ++i;
            continue;
        }

        // whitespace handlers
        if (c == ' ' || c == '\t' || c == '\n')
        {
            pendingSpace = true;
            ++i;
            continue;
        }

        // normalized floats
        if (isdigit(static_cast<unsigned char>(c)))
        {
            size_t j = i;
            while (j < input.size() && isdigit(static_cast<unsigned char>(input[j])))
                ++j;
            bool isFloat = (j < input.size() && input[j] == '.');
            if (isFloat)
            {
                ++j;
                while (j < input.size() && isdigit(static_cast<unsigned char>(input[j])))
                    ++j;
            }
            if (pendingSpace && !out.empty() && !lastIsNewline())
            {
                char prev = out.back();
                if (isalnum(static_cast<unsigned char>(prev)) || prev == '_')
                    out += ' ';
            }
            pendingSpace = false;
            string number = input.substr(i, j - i);
            if (isFloat)
            {
                try
                {
                    double value = stod(number);
                    ostringstream ss;
                    ss << fixed << setprecision(2) << value;
                    number = ss.str();
                }
                catch (...) //fallback
                {
                }
            }
            out += number;
            i = j;
            continue;
        }
        // identifiers/keywords
        // identifier/keyword.
        if (isalpha(static_cast<unsigned char>(c)) || c == '_')
        {
            size_t j = i + 1;
            while (j < input.size() &&
                   (isalnum(static_cast<unsigned char>(input[j])) ||
                    input[j] == '_'))
            {
                ++j;
            }
            string word = input.substr(i, j - i);

            // special handling for 'else' to put it on its own line
            if (word == "else")
            {
                trimTrailingSpace();
                while (!out.empty() && out.back() == '\n')
                    out.pop_back();
                if (!out.empty())
                    out += '\n';
                out += "else";
                out += '\n';
                pendingSpace = false;
                i = j;
                continue;
            }

            // standard spacing rule for identifiers
            if (pendingSpace && !out.empty() && !lastIsNewline())
            {
                char prev = out.back();
                if (isalnum(static_cast<unsigned char>(prev)) || prev == '_')
                    out += ' ';
            }
            pendingSpace = false;
            out += word;

            // 'if' and 'while' need a space before the upcoming '('
            if (word == "if" || word == "while")
            {
                pendingSpace = true;
            }

            i = j;
            continue;
        }

        // parentheses: handle the pending space before printing (
        if (c == '(')
        {
            trimTrailingSpace();
            if (pendingSpace && !out.empty() && !lastIsNewline())
                out += ' '; // then add the keyword space
            pendingSpace = false;
            out += '(';
            ++parenDepth;
            ++i;
            continue;
        }
        if (c == ')')
        {
            trimTrailingSpace();
            out += ')';
            if (parenDepth > 0)
                --parenDepth;
            pendingSpace = false;
            ++i;
            continue;
        }

        // brackets and commas
        if (c == '[' || c == ']')
        {
            trimTrailingSpace();
            out += c;
            pendingSpace = false;
            ++i;
            continue;
        }
        if (c == ',')
        {
            trimTrailingSpace();
            out += ',';
            pendingSpace = false;
            ++i;
            continue;
        }

        // semicolons end of statements
        if (c == ';')
        {
            trimTrailingSpace();
            out += ';';
            pendingSpace = false;
            if (parenDepth == 0)
                out += '\n';
            ++i;
            continue;
        }

        // curly braces
        if (c == '{')
        {
            trimTrailingSpace();
            out += '{';
            out += '\n';
            pendingSpace = false;
            ++i;
            continue;
        }
        if (c == '}')
        {
            trimTrailingSpace();
            while (!out.empty() && out.back() == '\n')
                out.pop_back();
            if (!out.empty())
                out += '\n';
            out += '}';
            out += '\n';
            pendingSpace = false;
            ++i;
            continue;
        }

        // operators, no spaces around them
        if (string("=+-*/%<>!&|").find(c) != string::npos)
        {
            trimTrailingSpace();
            out += c;
            pendingSpace = false;
            ++i;
            continue;
        }

        // fallback
        if (pendingSpace)
            pendingSpace = false;
        out += c;
        ++i;
    }

    // final cleanup
    trimTrailingSpace();
    while (!out.empty() && out.back() == '\n')
        out.pop_back();
    return out;
}

static string ruleText(antlr4::ParserRuleContext *ctx)
{
    if (!ctx || !ctx->getStart() || !ctx->getStop())
        return "";
    string raw = ctx->getStart()->getInputStream()->getText(
        antlr4::misc::Interval(ctx->getStart()->getStartIndex(), ctx->getStop()->getStopIndex()));
    return canonicalizeText(raw);
}

// blank line fixed, left recursive program rules
static string buildProgramText(CSubsetParser::ProgramContext *ctx)
{
    string unitText = ruleText(ctx->unit());
    if (ctx->program())
    {
        string left = buildProgramText(ctx->program());
        bool prevFuncDef = ctx->program()->unit() && ctx->program()->unit()->func_definition();
        bool currFuncDef = ctx->unit() && ctx->unit()->func_definition();
        string sep = (prevFuncDef && currFuncDef) ? "\n\n" : "\n";
        if (!left.empty() && !unitText.empty())
            return left + sep + unitText;
        return left + unitText;
    }
    return unitText;
}

// rebuilding text for left recursive statement rules
static string buildStatementsText(CSubsetParser::StatementsContext *ctx)
{
    string stmtText = ruleText(ctx->statement());
    if (ctx->statements())
    {
        string left = buildStatementsText(ctx->statements());
        if (!left.empty() && !stmtText.empty())
            return left + "\n" + stmtText;
        return left + stmtText;
    }
    return stmtText;
}

// logging helpers
void MyVisitor::logRule(antlr4::ParserRuleContext *ctx, const string &ruleName)
{
    if (!ctx || !ctx->getStart() || !ctx->getStop())
        return;
    int line = ctx->getStart()->getLine();
    string text = ruleText(ctx);
    logFile << "Line " << line << ": " << ruleName << "\n"
            << "\n"
            << text << "\n"
            << "\n";
}

void MyVisitor::reportError(int line, const string &msg)
{
    string full = "Error at line " + to_string(line) + ": " + msg;
    errorFile << full << "\n\n";
    logFile << full << "\n"
            << "\n";
    errorCount++;
}

string MyVisitor::getTypeFromSpecifier(CSubsetParser::Type_specifierContext *ctx)
{
    if (ctx->INT())
        return "INT";
    if (ctx->FLOAT())
        return "FLOAT";
    if (ctx->VOID())
        return "VOID";
    return "ERROR";
}

// Start / Program / Unit section
any MyVisitor::visitStart(CSubsetParser::StartContext *ctx)
{
    visit(ctx->program());
    // visit children first- bottom-up
    logFile << "Line " << ctx->getStart()->getLine() << ": start : program\n";
    logFile << "\n\n\n";
    symbolTable.print_all(logFile);
    logFile << "\n\n";
    logFile << "Total lines: " << totalLines << "\n";
    logFile << "Total errors: " << errorCount << "\n\n";
    return nullptr;
}

any MyVisitor::visitProgram(CSubsetParser::ProgramContext *ctx)
{
    if (ctx->program())
    {
        visit(ctx->program());
        visit(ctx->unit());
        int line = ctx->unit()->getStart()->getLine();
        // trial and error formatting :)
        logFile << "Line " << line << ": program : program unit\n"
                << "\n"
                << buildProgramText(ctx) << "\n"
                << "\n";
        if (ctx->unit()->func_definition())
            logFile << "\n\n";
        else
            logFile << "\n";
    }
    else
    {
        visit(ctx->unit());
        int line = ctx->unit()->getStart()->getLine();
        logFile << "Line " << line << ": program : unit\n"
                << "\n"
                << buildProgramText(ctx) << "\n"
                << "\n";
        if (ctx->unit()->func_definition())
            logFile << "\n\n";
        else
            logFile << "\n";
    }
    return nullptr;
}

any MyVisitor::visitUnit(CSubsetParser::UnitContext *ctx)
{
    if (ctx->var_declaration())
    {
        visit(ctx->var_declaration());
        logRule(ctx, "unit : var_declaration");
        logFile << "\n";
    }
    else if (ctx->func_declaration())
    {
        visit(ctx->func_declaration());
        logRule(ctx, "unit : func_declaration");
        logFile << "\n";
    }
    else if (ctx->func_definition())
    {
        visit(ctx->func_definition());
        logRule(ctx, "unit : func_definition");
        logFile << "\n\n";
    }
    return nullptr;
}

// Functions section
any MyVisitor::visitFunc_declaration(CSubsetParser::Func_declarationContext *ctx)
{
    string retType = any_cast<string>(visit(ctx->type_specifier()));

    symbolTable.enter_scope();       // consumes the next child id (jemon 1.1)
    symbolTable.exit_scope_silent(); // if declaration has no body then print nothing

    string name = ctx->ID()->getText();
    int line = ctx->getStart()->getLine();
    SymbolInfo *existing = symbolTable.lookUp(name);
    if (existing)
    {
        reportError(line, "Multiple declaration of " + name);
        return nullptr;
    }
    SymbolInfo *sym = new SymbolInfo(name, "FUNCTION");
    sym->setFunc(true);
    sym->setReturnType(retType);
    sym->setDefined(false);

    if (ctx->parameter_list())
    {
        auto params = any_cast<vector<pair<string, string>>>(
            visit(ctx->parameter_list()));
        for (auto &p : params)
            sym->addParam(p.first, p.second);
        logRule(ctx, "func_declaration : type_specifier ID LPAREN parameter_list RPAREN SEMICOLON");
    }
    else
    {
        logRule(ctx, "func_declaration : type_specifier ID LPAREN RPAREN SEMICOLON");
    }
    logFile << "\n";

    if (!symbolTable.Insert(sym, logFile))
    {
        delete sym;
        reportError(line, "Multiple declaration of " + name);
    }
    return nullptr;
}

any MyVisitor::visitFunc_definition(CSubsetParser::Func_definitionContext *ctx)
{
    // log the return type first
    string retType = any_cast<string>(visit(ctx->type_specifier()));
    string name = ctx->ID()->getText();
    int line = ctx->getStart()->getLine();

    // resolve the function symbol, remember errors
    SymbolInfo *existing = symbolTable.lookUp(name);
    SymbolInfo *sym = nullptr;
    bool errMultiDecl = false, errMultiDef = false, errRetMismatch = false;

    if (existing)
    {
        if (!existing->getIsFunc())
        {
            errMultiDecl = true; // name is a variable (int z(...)))
        }
        else if (existing->getIsDefined())
        {
            errMultiDef = true; // second def
        }
        else
        {
            if (existing->getReturnType() != retType)
                errRetMismatch = true;
            existing->setDefined(true);
            sym = existing;
        }
    }
    else
    {
        sym = new SymbolInfo(name, "FUNCTION");
        sym->setFunc(true);
        sym->setReturnType(retType);
        sym->setDefined(true);
        if (!symbolTable.Insert(sym, logFile))
        {
            delete sym;
            sym = nullptr;
        }
    }

    // enter function scope, parameters are inserted by visitParameter_list
    symbolTable.enter_scope();

    if (ctx->parameter_list())
    {
        // enable flag so visitparameter_list inserts variables into this scope
        g_inFuncDefinition = true;
        auto params = any_cast<vector<pair<string, string>>>(
            visit(ctx->parameter_list()));
        g_inFuncDefinition = false;

        // comparison with an earlier declaration (after the parameter_list logs)
        if (sym)
        {
            if (sym->getParamCount() == 0)
            {
                for (auto &p : params)
                    sym->addParam(p.first, p.second);
            }
            else if ((int)params.size() != sym->getParamCount())
            {
                reportError(line, "Total number of arguments mismatch with declaration in function " + name);
            }
            else
            {
                for (size_t i = 0; i < params.size(); i++)
                {
                    if (params[i].first != sym->getParamTypes()[i])
                        reportError(line, to_string(i + 1) + "th argument mismatch in function " + name);
                }
            }
        }

        // now reporting the defended errors
        if (errMultiDecl)
            reportError(line, "Multiple declaration of " + name);
        if (errMultiDef)
            reportError(line, "Multiple definition of function " + name);
        if (errRetMismatch)
            reportError(line, "Return type mismatch with function declaration in function " + name);
    }
    else
    {
        if (errMultiDecl)
            reportError(line, "Multiple declaration of " + name);
        if (errMultiDef)
            reportError(line, "Multiple definition of function " + name);
        if (errRetMismatch)
            reportError(line, "Return type mismatch with function declaration in function " + name);
    }

    // func er compound statement jate newscope niye jhamela na kore
    skipNextCompoundScope = true;
    visit(ctx->compound_statement());

    // Scope tables: exited child first, then every ancestor up to the root
    // debugged
    logFile << "\n\n\n";
    symbolTable.print_current(logFile); // the function scope (1.5)
    symbolTable.exit_scope_silent();
    logFile << "\n\n\n";
    symbolTable.print_all(logFile); // parent tables (ScopeTable # 1)
    logFile << "\n\n";

    // log the func_definition rule after body and scope tables
    if (ctx->parameter_list())
        logRule(ctx, "func_definition : type_specifier ID LPAREN parameter_list RPAREN compound_statement");
    else
        logRule(ctx, "func_definition : type_specifier ID LPAREN RPAREN compound_statement");
    logFile << "\n";

    return nullptr;
}

any MyVisitor::visitParameter_list(CSubsetParser::Parameter_listContext *ctx)
{
    vector<pair<string, string>> params;
    if (ctx->parameter_list())
    {
        params = any_cast<vector<pair<string, string>>>(
            visit(ctx->parameter_list()));
        string t = any_cast<string>(visit(ctx->type_specifier()));
        string n = ctx->ID() ? ctx->ID()->getText() : "";
        params.emplace_back(t, n);

        // for the already exists line
        if (g_inFuncDefinition && !n.empty())
        {
            if (symbolTable.lookUpCurrent(n))
                reportError(ctx->getStart()->getLine(), "Multiple declaration of " + n + " in parameter");
            else
            {
                SymbolInfo *psym = new SymbolInfo(n, t);
                if (!symbolTable.Insert(psym, logFile))
                    delete psym;
            }
        }
        logRule(ctx, "parameter_list : parameter_list COMMA type_specifier ID");
    }
    else
    {
        string t = any_cast<string>(visit(ctx->type_specifier()));
        string n = ctx->ID() ? ctx->ID()->getText() : "";
        params.emplace_back(t, n);

        if (g_inFuncDefinition && !n.empty())
        {
            if (symbolTable.lookUpCurrent(n))
                reportError(ctx->getStart()->getLine(), "Multiple declaration of " + n + " in parameter");
            else
            {
                SymbolInfo *psym = new SymbolInfo(n, t);
                if (!symbolTable.Insert(psym, logFile))
                    delete psym;
            }
        }
        logRule(ctx, ctx->ID() ? "parameter_list : type_specifier ID" : "parameter_list : type_specifier");
    }
    return params;
}

// Compound / Var Decl funcs
any MyVisitor::visitCompound_statement(CSubsetParser::Compound_statementContext *ctx)
{
    // if skipnextcompoundscope is true then we're inside a func def and the scope was already opened
    bool shouldEnter = !skipNextCompoundScope;
    if (shouldEnter)
        symbolTable.enter_scope();
    skipNextCompoundScope = false;

    if (ctx->statements())
        visit(ctx->statements());

    logRule(ctx, ctx->statements() ? "compound_statement : LCURL statements RCURL" : "compound_statement : LCURL RCURL");

    if (shouldEnter)
    {
        logFile << "\n\n\n";
        symbolTable.print_current(logFile); // the exited child table
        symbolTable.exit_scope_silent();
        logFile << "\n\n\n";
        symbolTable.print_all(logFile); // parent tables up to root
        logFile << "\n\n";
    }
    return nullptr;
}

any MyVisitor::visitVar_declaration(CSubsetParser::Var_declarationContext *ctx)
{
    string type = any_cast<string>(visit(ctx->type_specifier()));
    if (!ctx->type_specifier() || !ctx->declaration_list())
        return nullptr;

    // visit declaration_list first. it handles its own duplicate checking and logging.
    auto decls = any_cast<vector<tuple<string, bool, int>>>(
        visit(ctx->declaration_list())); // logs + duplicate errors

    if (type == "VOID")
    {
        reportError(ctx->getStart()->getLine(), "Variable type cannot be void");
        // not inserting anything for a void declaration
    }
    else
    {
        for (auto &d : decls)
        {
            string name = get<0>(d);
            if (symbolTable.lookUpCurrent(name))
                continue; // already reported above
            SymbolInfo *sym = new SymbolInfo(name, type);
            if (get<1>(d))
            {
                sym->setArray(true);
                sym->setArraySize(get<2>(d));
            }
            if (!symbolTable.Insert(sym, logFile))
                delete sym;
        }
    }

    logRule(ctx, "var_declaration : type_specifier declaration_list SEMICOLON");
    return nullptr;
}

any MyVisitor::visitType_specifier(CSubsetParser::Type_specifierContext *ctx)
{
    if (ctx->INT())
        logRule(ctx, "type_specifier : INT");
    else if (ctx->FLOAT())
        logRule(ctx, "type_specifier : FLOAT");
    else if (ctx->VOID())
        logRule(ctx, "type_specifier : VOID");
    return getTypeFromSpecifier(ctx);
}

any MyVisitor::visitDeclaration_list(CSubsetParser::Declaration_listContext *ctx)
{
    if (!ctx->ID())
        return vector<tuple<string, bool, int>>{};
    vector<tuple<string, bool, int>> list;
    string name = ctx->ID()->getText();

    if (ctx->declaration_list())
    {
        list = any_cast<vector<tuple<string, bool, int>>>(
            visit(ctx->declaration_list())); // left side logs first

        if (ctx->LTHIRD())
        {
            list.emplace_back(name, true, stoi(ctx->CONST_INT()->getText()));
            if (symbolTable.lookUpCurrent(name)) // check BEFORE this node's log
                reportError(ctx->getStart()->getLine(), "Multiple declaration of " + name);
            logRule(ctx, "declaration_list : declaration_list COMMA ID LTHIRD CONST_INT RTHIRD");
        }
        else
        {
            list.emplace_back(name, false, 0);
            if (symbolTable.lookUpCurrent(name))
                reportError(ctx->getStart()->getLine(), "Multiple declaration of " + name);
            logRule(ctx, "declaration_list : declaration_list COMMA ID");
        }
    }
    else
    {
        if (ctx->LTHIRD())
        {
            list.emplace_back(name, true, stoi(ctx->CONST_INT()->getText()));
            if (symbolTable.lookUpCurrent(name))
                reportError(ctx->getStart()->getLine(), "Multiple declaration of " + name);
            logRule(ctx, "declaration_list : ID LTHIRD CONST_INT RTHIRD");
        }
        else
        {
            list.emplace_back(name, false, 0);
            if (symbolTable.lookUpCurrent(name))
                reportError(ctx->getStart()->getLine(), "Multiple declaration of " + name);
            logRule(ctx, "declaration_list : ID");
        }
    }
    return list;
}

// Statements visitors
any MyVisitor::visitStatements(CSubsetParser::StatementsContext *ctx)
{
    if (ctx->statements())
    {
        visit(ctx->statements());
        visit(ctx->statement());
        int line = ctx->statement()->getStart()->getLine();
        logFile << "Line " << line << ": statements : statements statement\n"
                << "\n"
                << buildStatementsText(ctx) << "\n"
                << "\n\n";
    }
    else
    {
        visit(ctx->statement());
        int line = ctx->statement()->getStart()->getLine();
        logFile << "Line " << line << ": statements : statement\n"
                << "\n"
                << buildStatementsText(ctx) << "\n"
                << "\n\n";
    }
    return nullptr;
}

any MyVisitor::visitStatement(CSubsetParser::StatementContext *ctx)
{
    if (ctx->var_declaration())
    {
        visit(ctx->var_declaration());
        logRule(ctx, "statement : var_declaration");
    }
    else if (ctx->FOR())
    {
        visit(ctx->expression_statement(0));
        visit(ctx->expression_statement(1));
        if (ctx->expression())
            visit(ctx->expression());
        visit(ctx->statement(0));
        logRule(ctx, "statement : FOR LPAREN expression_statement expression_statement expression RPAREN statement");
    }
    else if (ctx->IF() && ctx->ELSE())
    {
        visit(ctx->expression());
        visit(ctx->statement(0));
        visit(ctx->statement(1));
        logRule(ctx, "statement : IF LPAREN expression RPAREN statement ELSE statement");
    }
    else if (ctx->IF())
    {
        visit(ctx->expression());
        visit(ctx->statement(0));
        logRule(ctx, "statement : IF LPAREN expression RPAREN statement");
    }
    else if (ctx->WHILE())
    {
        visit(ctx->expression());
        visit(ctx->statement(0));
        logRule(ctx, "statement : WHILE LPAREN expression RPAREN statement");
    }
    else if (ctx->PRINTLN())
    {
        string name = ctx->ID()->getText();
        if (!symbolTable.lookUp(name))
            reportError(ctx->getStart()->getLine(), "Undeclared variable " + name);
        logRule(ctx, "statement : PRINTLN LPAREN ID RPAREN SEMICOLON");
    }
    else if (ctx->RETURN())
    {
        visit(ctx->expression());
        logRule(ctx, "statement : RETURN expression SEMICOLON");
    }
    else if (ctx->compound_statement())
    {
        visit(ctx->compound_statement());
        logRule(ctx, "statement : compound_statement");
    }
    else if (!ctx->expression_statement().empty())
    {
        visit(ctx->expression_statement(0));
        logRule(ctx, "statement : expression_statement");
    }
    logFile << "\n"; // statements get 2 blanks total
    return nullptr;
}

any MyVisitor::visitExpression_statement(CSubsetParser::Expression_statementContext *ctx)
{
    if (ctx->expression())
    {
        visit(ctx->expression());
        logRule(ctx, "expression_statement : expression SEMICOLON");
    }
    else
    {
        logRule(ctx, "expression_statement : SEMICOLON");
    }
    return nullptr;
}

// Expressions and type checking visitors
any MyVisitor::visitVariable(CSubsetParser::VariableContext *ctx)
{
    string name = ctx->ID()->getText();
    int line = ctx->getStart()->getLine();
    SymbolInfo *sym = symbolTable.lookUp(name);
    if (!sym)
    {
        reportError(line, "Undeclared variable " + name);
        if (ctx->LTHIRD())
            logRule(ctx, "variable : ID LTHIRD expression RTHIRD");
        else
            logRule(ctx, "variable : ID");
        return string("ERROR");
    }
    // array access
    if (ctx->LTHIRD())
    {
        auto idxType = any_cast<string>(visit(ctx->expression()));
        if (!sym->getIsArray())
            reportError(line, name + " not an array");
        else if (idxType != "INT")
            reportError(line, "Expression inside third brackets not an integer");
        logRule(ctx, "variable : ID LTHIRD expression RTHIRD");
        return sym->getType();
    }
    else
    {
        if (sym->getIsFunc())
        {
            reportError(line, "Type mismatch, " + name + " is a function");
            logRule(ctx, "variable : ID");
            return string("ERROR");
        }
        if (sym->getIsArray())
        {
            reportError(line, "Type mismatch, " + name + " is an array");
            logRule(ctx, "variable : ID");
            return string("ERROR");
        }
        logRule(ctx, "variable : ID");
        return sym->getType();
    }
}

any MyVisitor::visitExpression(CSubsetParser::ExpressionContext *ctx)
{
    if (ctx->ASSIGNOP())
    {
        auto leftType = any_cast<string>(visit(ctx->variable()));
        auto rightType = any_cast<string>(visit(ctx->logic_expression()));
        int line = ctx->getStart()->getLine();
        if (leftType == "ERROR" || rightType == "ERROR")
        {
            logRule(ctx, "expression : variable ASSIGNOP logic_expression");
            return string("ERROR");
        }
        if (leftType == "VOID" || rightType == "VOID")
        {
            reportError(line, "Void function used in expression");
            logRule(ctx, "expression : variable ASSIGNOP logic_expression");
            return string("ERROR");
        }

        // type mismatch checking 
        if (leftType == "INT" && rightType == "FLOAT")
            reportError(line, "Type Mismatch");
        else if (leftType != rightType && !(leftType == "FLOAT" && rightType == "INT"))
            reportError(line, "Type Mismatch");
        logRule(ctx, "expression : variable ASSIGNOP logic_expression");
        return leftType;
    }
    else
    {
        auto t = visit(ctx->logic_expression());
        logRule(ctx, "expression : logic expression");
        return t;
    }
}

any MyVisitor::visitLogic_expression(CSubsetParser::Logic_expressionContext *ctx)
{
    if (ctx->LOGICOP())
    {
        visit(ctx->rel_expression(0));
        visit(ctx->rel_expression(1));
        logRule(ctx, "logic_expression : rel_expression LOGICOP rel_expression");
        // relational/logic ops always return int
        return string("INT");
    }
    else
    {
        auto t = visit(ctx->rel_expression(0));
        logRule(ctx, "logic_expression : rel_expression");
        return t;
    }
}

any MyVisitor::visitRel_expression(CSubsetParser::Rel_expressionContext *ctx)
{
    if (ctx->RELOP())
    {
        visit(ctx->simple_expression(0));
        visit(ctx->simple_expression(1));
        logRule(ctx, "rel_expression : simple_expression RELOP simple_expression");
        return string("INT");
    }
    else
    {
        auto t = visit(ctx->simple_expression(0));
        logRule(ctx, "rel_expression : simple_expression");
        return t;
    }
}

any MyVisitor::visitSimple_expression(CSubsetParser::Simple_expressionContext *ctx)
{
    if (ctx->ADDOP())
    {
        auto t1 = any_cast<string>(visit(ctx->simple_expression()));
        auto t2 = any_cast<string>(visit(ctx->term()));
        logRule(ctx, "simple_expression : simple_expression ADDOP term");
        // if either operand is FLOAT, the result is FLOAT
        if (t1 == "FLOAT" || t2 == "FLOAT")
            return string("FLOAT");
        return string("INT");
    }
    else
    {
        auto t = visit(ctx->term());
        logRule(ctx, "simple_expression : term");
        return t;
    }
}

any MyVisitor::visitTerm(CSubsetParser::TermContext *ctx)
{
    if (ctx->MULOP())
    {
        auto t1 = any_cast<string>(visit(ctx->term()));
        auto t2 = any_cast<string>(visit(ctx->unary_expression()));
        string op = ctx->MULOP()->getText();
        int line = ctx->getStart()->getLine();

        // void function used inside arithmetic ... error between the children
        // logs and the term log
        if (t1 == "VOID" || t2 == "VOID")
        {
            reportError(line, "Void function used in expression");
            logRule(ctx, "term : term MULOP unary_expression");
            return string("ERROR");
        }
        if (op == "%")
        {
            if (t1 != "INT" || t2 != "INT")
                reportError(line, "Non-Integer operand on modulus operator");
            if (ctx->unary_expression()->getText() == "0")
                reportError(line, "Modulus by Zero");
            logRule(ctx, "term : term MULOP unary_expression");
            return string("INT");
        }
        logRule(ctx, "term : term MULOP unary_expression");
        if (t1 == "FLOAT" || t2 == "FLOAT")
            return string("FLOAT");
        return string("INT");
    }
    else
    {
        auto t = visit(ctx->unary_expression());
        logRule(ctx, "term : unary_expression");
        return t;
    }
}

any MyVisitor::visitUnary_expression(CSubsetParser::Unary_expressionContext *ctx)
{
    if (ctx->ADDOP())
    {
        auto t = visit(ctx->unary_expression());
        logRule(ctx, "unary_expression : ADDOP unary_expression");
        return t;
    }
    else if (ctx->NOT())
    {
        visit(ctx->unary_expression());
        logRule(ctx, "unary_expression : NOT unary expression"); // Space instead of underscore
        return string("INT");
    }
    else
    {
        auto t = visit(ctx->factor());
        logRule(ctx, "unary_expression : factor");
        return t;
    }
}

any MyVisitor::visitFactor(CSubsetParser::FactorContext *ctx)
{
    if (ctx->variable() && !ctx->INCOP() && !ctx->DECOP())
    {
        auto t = visit(ctx->variable());
        logRule(ctx, "factor : variable");
        return t;
    }
    // func call
    else if (ctx->ID() && ctx->LPAREN())
    {
        string name = ctx->ID()->getText();
        int line = ctx->getStart()->getLine();
        SymbolInfo *sym = symbolTable.lookUp(name);
        vector<string> argTypes;
        if (ctx->argument_list())
            argTypes = any_cast<vector<string>>(visit(ctx->argument_list()));

        if (!sym)
        {
            reportError(line, "Undeclared function " + name);
            logRule(ctx, "factor : ID LPAREN argument_list RPAREN");
            return string("ERROR");
        }
        if (!sym->getIsFunc())
        {
            reportError(line, name + " is not a function");
            logRule(ctx, "factor : ID LPAREN argument_list RPAREN");
            return string("ERROR");
        }
        if ((int)argTypes.size() != sym->getParamCount())
        {
            reportError(line, "Total number of arguments mismatch in function " + name);
        }
        else
        {
            for (size_t i = 0; i < argTypes.size(); i++)
            {
                if (argTypes[i] == "ERROR")
                    continue; // error chain kora jabena
                if (argTypes[i] != sym->getParamTypes()[i] &&
                    !(argTypes[i] == "INT" && sym->getParamTypes()[i] == "FLOAT"))
                {
                    reportError(line, to_string(i + 1) + "th argument mismatch in function " + name);
                    break; // only FIRST mismatch is reported
                }
            }
        }
        logRule(ctx, "factor : ID LPAREN argument_list RPAREN");
        return sym->getReturnType();
    }
    // parenthesized expression
    else if (ctx->LPAREN())
    {
        auto t = visit(ctx->expression());
        logRule(ctx, "factor : LPAREN expression RPAREN");
        return t;
    }
    else if (ctx->CONST_INT())
    {
        logRule(ctx, "factor : CONST_INT");
        return string("INT");
    }
    else if (ctx->CONST_FLOAT())
    {
        logRule(ctx, "factor : CONST_FLOAT");
        return string("FLOAT");
    }
    // postfix increment/decrement
    else if (ctx->INCOP() || ctx->DECOP())
    {
        auto t = visit(ctx->variable());
        logRule(ctx, ctx->INCOP() ? "factor : variable INCOP" : "factor : variable DECOP");
        return t;
    }
    return string("ERROR");
}

any MyVisitor::visitArgument_list(CSubsetParser::Argument_listContext *ctx)
{
    if (ctx->arguments())
    {
        auto args = visit(ctx->arguments());
        logRule(ctx, "argument_list : arguments");
        return args;
    }
    else
    {
        logRule(ctx, "argument_list : ");
        return vector<string>{};
    }
}

any MyVisitor::visitArguments(CSubsetParser::ArgumentsContext *ctx)
{
    vector<string> args;
    if (ctx->arguments())
    {
        args = any_cast<vector<string>>(visit(ctx->arguments()));
        args.push_back(any_cast<string>(visit(ctx->logic_expression())));
        logRule(ctx, "arguments : arguments COMMA logic_expression");
    }
    else
    {
        args.push_back(any_cast<string>(visit(ctx->logic_expression())));
        logRule(ctx, "arguments : logic_expression");
    }
    return args;
}