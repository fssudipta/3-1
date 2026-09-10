#include <iostream>
#include <thread>
#include <semaphore.h>

using namespace std;

sem_t lock;

bool A = false;
bool B = false;
bool C = false;

void print(char ch)
{
    while (true)
    {
        sem_wait(&lock);

        cout << ch;

        if (ch == 'A')
            A = true;
        else if (ch == 'B')
            B = true;
        else
            C = true;

        int different = A + B + C;

        if (different >= 2)
        {
            cout << "$" << endl;

            A = B = C = false;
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