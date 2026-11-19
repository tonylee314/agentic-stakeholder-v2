package OrderSequence {
    doc /* Test fixture for the sequence diagram: three lifelines and six ordered messages. */

    item def Inquiry;
    item def Quote;
    item def Order;
    item def Reservation;
    item def Confirmation;

    part def Customer;
    part def Sales;
    part def Warehouse;

    occurrence def OrderInteraction {
        part customer : Customer {
            event occurrence sendInquiry;
            event occurrence receiveQuote;
            event occurrence sendOrder;
            event occurrence receiveConfirmation;
        }
        part sales : Sales {
            event occurrence receiveInquiry;
            event occurrence sendQuote;
            event occurrence receiveOrder;
            event occurrence sendReserve;
            event occurrence receiveReserved;
            event occurrence sendConfirmation;
        }
        part warehouse : Warehouse {
            event occurrence receiveReserve;
            event occurrence sendReserved;
        }

        message inquiry of Inquiry from customer.sendInquiry to sales.receiveInquiry;
        then message quote of Quote from sales.sendQuote to customer.receiveQuote;
        then message order of Order from customer.sendOrder to sales.receiveOrder;
        then message reserve of Reservation from sales.sendReserve to warehouse.receiveReserve;
        then message reserved of Reservation from warehouse.sendReserved to sales.receiveReserved;
        then message confirm of Confirmation from sales.sendConfirmation to customer.receiveConfirmation;
    }
}
