def get_positive_int(prompt):
    while True:
        try:
            value = int(input(prompt))
            if value < 0:
                print("Please enter a non-negative number.")
            else:
                return value
        except ValueError:
            print("Invalid input. Please enter a valid number.")

def hostel_flow():
    rent = get_positive_int("Enter hostel rent: ")
    foods = get_positive_int("Enter the amount spent on food: ")
    transport = get_positive_int("Enter the amount spent on transport: ")
    total = rent + foods + transport
    print(f"Total amount you have to pay (Hostel): {total}\n")

def flat_flow():
    rent = get_positive_int("Enter flat rent: ")
    foods = get_positive_int("Enter the amount spent on food: ")
    electricity = get_positive_int("Enter the amount spent on electricity: ")
    maintenance = get_positive_int("Enter the maintenance charges: ")
    transport = get_positive_int("Enter the amount spent on transport: ")
    number_of_persons = get_positive_int("Enter the number of persons sharing the rent: ")
    total = rent + foods + electricity + maintenance + transport
    if number_of_persons > 0:
        share = total / number_of_persons
        print(f"Your share (Flat): {share}\n")
    else:
        print("Number of persons must be greater than 0.\n")

def pg_flow():
    rent = get_positive_int("Enter PG rent: ")
    foods = get_positive_int("Enter the amount spent on food: ")
    electricity = get_positive_int("Enter the amount spent on electricity: ")
    transport = get_positive_int("Enter the amount spent on transport: ")
    laundry = get_positive_int("Enter the amount spent on laundry: ")
    misc = get_positive_int("Enter other miscellaneous expenses: ")
    number_of_persons = get_positive_int("Enter the number of persons sharing the rent: ")
    total = rent + foods + electricity + transport + laundry + misc
    if number_of_persons > 0:
        share = total / number_of_persons
        print(f"Your share (PG): {share}\n")
    else:
        print("Number of persons must be greater than 0.\n")

def main():
    while True:
        print("Choose one number:")
        print("1 Hostel")
        print("2 Flat")
        print("3 PG")
        print("4 Exit")
        choice = input("Enter your choice (1-4): ")
        if choice == '4':
            print("Exiting...")
            break
        elif choice == '1':
            hostel_flow()
        elif choice == '2':
            flat_flow()
        elif choice == '3':
            pg_flow()
        else:
            print("Invalid choice. Please enter a number from 1 to 4.\n")

if __name__ == "__main__":
    main()