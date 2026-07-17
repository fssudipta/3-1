.MODEL SMALL
.STACK 100H
.DATA
.CODE

MAIN PROC
    
    MOV AX, 07FFFh   ; unsigned: 32767, signed: +32767
    MOV BX, 08000h   ; unsigned: 32768, signed: -32768
    CMP AX, BX
    
    JA CASE_JA       ; unsigned: CF=1
    JG CASE_JG       ; signed: SF=1, OF=1
    
CASE_JA:
    MOV CX, 1
    JMP END_CASE
    
CASE_JG:
    MOV CX, 2
    JMP END_CASE

END_CASE:
    MOV AH, 4CH
    INT 21H

MAIN ENDP
END MAIN