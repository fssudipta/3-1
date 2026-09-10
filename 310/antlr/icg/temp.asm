func:
	PUSH EBP
	MOV EBP, ESP
	SUB ESP, 4
; Line 3: if
	MOV EAX, 0
	PUSH EAX
	MOV EAX, [EBP+8]
	POP EBX
	CMP EAX, EBX
	JE L1
	MOV EAX, 0
	JMP L2
L1:
	MOV EAX, 1
L2:
	TEST EAX, EAX
	JE L0
; Line 3: return
	MOV EAX, 0
	JMP func_exit
L0:
; Line 4: expression_statement
	MOV EAX, [EBP+8]
	MOV [EBP-4], EAX
; Line 5: return
	MOV EAX, [EBP-4]
	PUSH EAX
	MOV EAX, 1
	PUSH EAX
	MOV EAX, [EBP+8]
	POP EBX
	SUB EAX, EBX
	PUSH EAX
	CALL func
	POP EBX
	ADD EAX, EBX
	JMP func_exit
func_exit:
	ADD ESP, 4
	POP EBP
	RET 4

func2:
	PUSH EBP
	MOV EBP, ESP
	SUB ESP, 4
; Line 10: if
	MOV EAX, 0
	PUSH EAX
	MOV EAX, [EBP+8]
	POP EBX
	CMP EAX, EBX
	JE L4
	MOV EAX, 0
	JMP L5
L4:
	MOV EAX, 1
L5:
	TEST EAX, EAX
	JE L3
; Line 10: return
	MOV EAX, 0
	JMP func2_exit
L3:
; Line 11: expression_statement
	MOV EAX, [EBP+8]
	MOV [EBP-4], EAX
; Line 12: return
	MOV EAX, [EBP-4]
	PUSH EAX
	MOV EAX, 1
	PUSH EAX
	MOV EAX, [EBP+8]
	POP EBX
	SUB EAX, EBX
	PUSH EAX
	CALL func
	POP EBX
	ADD EAX, EBX
	JMP func2_exit
func2_exit:
	ADD ESP, 4
	POP EBP
	RET 4

main:
	PUSH EBP
	MOV EBP, ESP
	SUB ESP, 4
; Line 17: expression_statement
	MOV EAX, 7
	PUSH EAX
	CALL func
	MOV [EBP-4], EAX
; Line 18: println(a)
	PUSH EAX
	MOV EAX, [EBP-4]
	CALL OUTDEC
	POP EAX
; Line 19: return
	MOV EAX, 0
	JMP main_exit
main_exit:
	MOV EAX, 1
	XOR EBX, EBX
	INT 0x80
	ADD ESP, 4
	POP EBP
	RET 0

