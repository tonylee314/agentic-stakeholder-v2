package DeliveryDrone {
    doc /* A small quadcopter that delivers parcels up to 2 kg within 5 km. */

    private import ScalarValues::*;

    requirement def PayloadReq {
        doc /* The drone shall carry a payload of at least 2 kg. */
        subject drone : Drone;
        attribute minPayload : Real = 2.0;
    }
    requirement def RangeReq {
        doc /* The drone shall complete a 5 km round trip on one charge. */
        subject drone : Drone;
    }
    requirement def GeofenceReq {
        doc /* The drone shall never leave the approved flight corridor. */
        subject drone : Drone;
    }
    requirement payload : PayloadReq;
    requirement range : RangeReq;
    requirement geofence : GeofenceReq;

    port def PowerPort { out attribute watts : Real; }
    port def CommandPort { in attribute thrustCmd : Real; }
    port def DataPort { out attribute position : Real; }

    part def Battery {
        attribute capacityWh : Real = 180.0;
        port powerOut : PowerPort;
    }
    part def Motor {
        port powerIn : ~PowerPort;
        port cmdIn : CommandPort;
    }
    part def FlightController {
        doc /* Autopilot running navigation, geofence and motor mixing. */
        port gpsIn : ~DataPort;
        port motorCmd : ~CommandPort;
    }
    part def GPS { port posOut : DataPort; }
    part def PayloadBay { attribute maxMass : Real = 2.5; }

    part def Drone {
        doc /* System of interest. */
        part battery : Battery;
        part motors : Motor[4];
        part fc : FlightController;
        part gps : GPS;
        part bay : PayloadBay;

        connect battery.powerOut to motors.powerIn;
        connect gps.posOut to fc.gpsIn;
        connect fc.motorCmd to motors.cmdIn;
    }

    constraint def Endurance {
        in capacityWh : Real;
        in powerW : Real;
        in flightMin : Real;
        flightMin == capacityWh / powerW * 60
    }

    part def Customer;
    use case def DeliverParcel {
        subject drone : Drone;
        actor customer : Customer;
    }

    state def FlightModes {
        entry; then grounded;
        state grounded;
        state takeoff;
        state cruise;
        state landing;
        state returnHome;
        transition first grounded accept Launch then takeoff;
        transition first takeoff then cruise;
        transition first cruise accept AtDestination then landing;
        transition first cruise accept LowBattery then returnHome;
        transition first returnHome then landing;
        transition first landing then grounded;
    }
    attribute def Launch;
    attribute def AtDestination;
    attribute def LowBattery;

    satisfy payload by Drone::bay;
    satisfy range by Drone::battery;
}
