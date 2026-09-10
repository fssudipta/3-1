#include <iostream>
#include <thread>
#include <semaphore.h>

using namespace std;

sem_t semA;
sem_t semB;

void printA()
{
    cout << "A";
    sem_post(&semA);
}

void printB()
{
    cout << "B";
    sem_post(&semB);
}

void printC()
{
    sem_wait(&semA);
    sem_wait(&semB);

    cout << "C";
}

int main()
{
    sem_init(&semA, 0, 0);
    sem_init(&semB, 0, 0);

    thread t1(printA);
    thread t2(printB);
    thread t3(printC);

    t1.join();
    t2.join();
    t3.join();

    sem_destroy(&semA);
    sem_destroy(&semB);
}