/*
Run two threads.
a. Thread1 prints ‘0 ’ in an infinite loop one at a time
b. Thread2 prints ‘1 ’ in an infinite loop one at a time
Now, these two threads should run in a that at any point in time, the difference between the number of ‘0’s printed
and the number of ‘1’s printed is at most 2. The output may look like 0 1 1 1 0 0 0 0 1 …
Implement this using two counting semaphores only. Create a file .cpp and submit it

*/

#include <bits/stdc++.h>
#include <pthread.h>
#include <semaphore.h>

using namespace std;

sem_t zeroSem, oneSem;

void printZero()
{
    while(true)
    {
        sem_wait(&zeroSem);
        cout<< "0 "<<flush;
        sem_post(&oneSem);
    }
}

void printOne()
{
    while(true)
    {
        sem_wait(&oneSem);
        cout<< "1 "<<flush;
        sem_post(&zeroSem);
    }
}

int main()
{
    sem_init(&zeroSem, 0, 2);
    sem_init(&oneSem, 0, 2);
    thread t1(printZero);
    thread t2(printOne);
    t1.join(), t2.join();
    sem_destroy(&zeroSem);
    sem_destroy(&oneSem);
    return 0;
}