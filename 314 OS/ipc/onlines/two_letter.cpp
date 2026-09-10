#include <iostream>
#include <thread>
#include <semaphore.h>

using namespace std;

sem_t semA;
sem_t semB;

void A()
{
    while (true)
    {
        sem_wait(&semA);

        cout << "A" << flush;

        sem_post(&semB);
    }
}

void B()
{
    while (true)
    {
        sem_wait(&semB);

        cout << "B" << flush;

        sem_post(&semA);
    }
}

int main()
{
    sem_init(&semA, 0, 3);
    sem_init(&semB, 0, 3);

    thread t1(A);
    thread t2(B);

    t1.join();
    t2.join();

    sem_destroy(&semA);
    sem_destroy(&semB);
}