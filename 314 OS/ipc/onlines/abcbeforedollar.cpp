#include <iostream>
#include <thread>
#include <semaphore.h>

using namespace std;

sem_t lock;

bool hasA = false;
bool hasB = false;
bool hasC = false;

void print(char ch)
{
    while (true)
    {
        sem_wait(&lock);

        cout << ch << flush;

        if (ch == 'A')
            hasA = true;
        else if (ch == 'B')
            hasB = true;
        else
            hasC = true;

        if (hasA && hasB && hasC)
        {
            cout << "$" << endl;

            hasA = false;
            hasB = false;
            hasC = false;
        }

        sem_post(&lock);
    }
}

int main()
{
    sem_init(&lock, 0, 1);

    thread t1(print, 'A');
    thread t2(print, 'B');
    thread t3(print, 'C');

    t1.join();
    t2.join();
    t3.join();

    sem_destroy(&lock);
}