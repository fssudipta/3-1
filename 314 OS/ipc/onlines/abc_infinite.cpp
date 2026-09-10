/*
Run three threads.
a. Thread1 prints ‘A’ in an infinite loop
b. Thread2 prints ‘B’ in an infinite loop
c. Thread3 prints ‘C’ in an infinite loop
Now, these three threads should run independently. At each iteration, L letters are printed in a
line followed by a $. There are N iterations.
Input format: <iteration count> <number of letters per line>
Input: 3 10
Output:
ABCBCBCBAC$ [iteration 1]
CBAABCACBB$ [iteration 2]
BACBCABABA$ [iteration 3]
Note that the letters can appear in any sequence.
Implement this using one semaphore only.
Create a file <student_id>.cpp and submit it.
*/


#include <bits/stdc++.h>
#include <pthread.h>
#include <semaphore.h>

using namespace std;

sem_t sem;
int currCount=0;
int iter=0, N, L;

void printLetter(char ch)
{
    while(true)
    {
        sem_wait(&sem);
        if(iter>=N)
        {
            sem_post(&sem);
            return;
        }
        cout<<ch;
        currCount++;
        if (currCount ==L)
        {
            cout<<"$"<<endl;
            currCount=0;
            iter++;
        }
        sem_post(&sem);
        this_thread::yield();
    }
}

int main()
{
    cin>>N>>L;
    sem_init(&sem, 0, 1);
    thread t1(printLetter, 'A');
    thread t2(printLetter, 'B');
    thread t3(printLetter, 'C');
    t1.join(), t2.join(), t3.join();
    sem_destroy(&sem);
    return  0;
}