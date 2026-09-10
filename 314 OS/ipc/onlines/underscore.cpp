/*
Run two threads.
a. Thread1 prints _
b. Thread 2 prints +
Take an input N from the user. Now, these two threads should run in a way that the following
pattern is printed on the console.
_________+
________++
_______+++
______++++
_____+++++
Here, N = 10. The first line prints 9 ‘_’ and 1 ‘+’. The last line prints 5 ‘_’ and 5 ‘+’.
Implement this using semaphores only.
Create a file <student_id>.cpp and submit it.
*/

#include <bits/stdc++.h>
#include <thread>
#include <semaphore.h>

using namespace std;

sem_t underscore;
sem_t pluss;
sem_t doneunder;
sem_t doneplus;

int n;

void printunder()
{
    for (int i = 1; i <= n / 2; i++)
    {
        // Wait for permission for each '_'
        for (int j = 0; j < n - i; j++)
        {
            sem_wait(&underscore);
            cout << "_";
        }

        // Tell main that all '_' for this iteration are printed
        sem_post(&doneunder);
    }
}

void printplus()
{
    for (int i = 1; i <= n / 2; i++)
    {
        // Wait for permission for each '+'
        for (int j = 0; j < i; j++)
        {
            sem_wait(&pluss);
            cout << "+";
        }

        // Tell main that all '+' for this iteration are printed
        sem_post(&doneplus);
    }
}

int main()
{
    cin >> n;

    sem_init(&underscore, 0, 0);
    sem_init(&pluss, 0, 0);
    sem_init(&doneunder, 0, 0);
    sem_init(&doneplus, 0, 0);

    thread t1(printunder);
    thread t2(printplus);

    for (int i = 1; i <= n / 2; i++)
    {
        // Give '_' thread permission
        for (int j = 0; j < n - i; j++)
        {
            sem_post(&underscore);
        }

        // IMPORTANT:
        // Wait until '_' thread finishes
        sem_wait(&doneunder);

        // Now give '+' thread permission
        for (int j = 0; j < i; j++)
        {
            sem_post(&pluss);
        }

        // Wait until '+' thread finishes
        sem_wait(&doneplus);

        cout << endl;
    }

    t1.join();
    t2.join();

    sem_destroy(&underscore);
    sem_destroy(&pluss);
    sem_destroy(&doneunder);
    sem_destroy(&doneplus);

    return 0;
}

// g++ -std=c++20 -pthread underscore.cpp -o program