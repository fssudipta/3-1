.MODEL SMALL
.STACK 100H
.DATA
.CODE
MAIN PROC
    MOV AH, 1   ; read char func
    INT 21H                  
    CMP AL, 'A' ; char>='A'
    JNGE END_IF ; no exit
    CMP AL, 'Z' ; similar
    JNLE END_IF
    
    MOV DL, AL
    MOV AH, 2
    INT 21H

END_IF:
    MOV AH, 4CH
    INT 21H
    
MAIN ENDP
END MAIN