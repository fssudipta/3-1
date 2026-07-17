.MODEL SMALL
.STACK 100H
.DATA

.CODE 
MAIN PROC
    
    MOV AH, 2       ; print char func
    MOV CX, 26      ; 26 char
    MOV DL, 65      ; first A
           
    ; in this case we can do these
    ; var 1
    ; MOV AH, 2
    ;MOV CX, 26
    ;MOV DL, 90      ; 90 is decimal for 'Z'
    
;PRINT_LOOP:
    ;INT 21H
    ;DEC DL          ; Decrement to go backwards (Z -> Y -> X)
    ;LOOP PRINT_LOOP 
    
PRINT_LOOP:
    INT 21H
    INC DL
    DEC CX
    JNZ PRINT_LOOP
    
    ;interrupt to exit
    MOV AH, 4CH
    INT 21H
    
MAIN ENDP
END MAIN