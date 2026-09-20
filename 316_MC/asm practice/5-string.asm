.MODEL SMALL
.STACK 100H
.DATA

; string to be printed
STRING DB 'hello world', '$'

.CODE
MAIN PROC
    MOV AX, @DATA
    MOV DS, AX
    
    ; load address of the string
    LEA DX, STRING
      
    ; output the string
    ; loaded in string
    MOV AH, 09H
    INT 21H
           
    ; interrupt to exit
    MOV AH, 4CH
    INT 21H  
    
MAIN ENDP
END MAIN