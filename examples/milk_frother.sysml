package MilkFrotherModel {
    doc /* System model of a countertop electric milk frother, the design
           challenge used in the frother_gabm fixation study. */

    private import ScalarValues::*;
    private import ISQ::*;

    // ------------------------------------------------------------------
    package Requirements {
        doc /* Stakeholder and system requirements for the frother. */

        requirement def FrothQualityReq {
            doc /* Milk shall be frothed to at least double its volume. */
            subject frother : MilkFrother;
            attribute minVolumeRatio : Real = 2.0;
            require constraint { frother.foamRatio >= minVolumeRatio }
        }

        requirement def CycleTimeReq {
            doc /* A full frothing cycle shall complete within 120 s. */
            subject frother : MilkFrother;
            attribute maxCycleTime : Real = 120.0;
        }

        requirement def SurfaceTempReq {
            doc /* Outer surface temperature shall stay below 45 C for safe handling. */
            subject frother : MilkFrother;
            attribute maxSurfaceTemp : Real = 45.0;
        }

        requirement def CleanabilityReq {
            doc /* The jug and whisk shall be removable for washing. */
            subject frother : MilkFrother;
        }

        requirement frothQuality : FrothQualityReq;
        requirement cycleTime : CycleTimeReq;
        requirement surfaceTemp : SurfaceTempReq;
        requirement cleanability : CleanabilityReq;
    }

    // ------------------------------------------------------------------
    package Structure {
        doc /* Physical architecture: definitions (BDD) and the assembled frother (IBD). */

        port def PowerPort {
            in attribute voltage : Real;
        }
        port def TorquePort {
            out attribute torque : Real;
        }
        port def HeatPort {
            out attribute heatFlow : Real;
        }
        item def Milk {
            attribute volume : Real;
            attribute temperature : Real;
        }

        part def PowerBase {
            doc /* Mains-connected base with the controller and induction coil. */
            port mainsIn : PowerPort;
            port coilOut : HeatPort;
            port driveOut : TorquePort;
            part controller : Controller;
        }
        part def Controller {
            doc /* Microcontroller that runs the frothing modes and the thermal cut-off. */
            attribute targetTemp : Real;
        }
        part def Jug {
            doc /* Removable stainless steel jug that holds the milk. */
            attribute capacity : Real = 0.3;
            port heatIn : ~HeatPort;
        }
        part def MagneticWhisk {
            doc /* Whisk driven through the jug wall by a magnetic coupling. */
            port driveIn : ~TorquePort;
            attribute rpm : Real;
        }
        part def Lid {
            doc /* Insulated lid that limits spills and heat loss. */
        }

        part def MilkFrother {
            doc /* The system of interest. */
            attribute foamRatio : Real;
            attribute cycleTime : Real;
            attribute surfaceTemp : Real;

            part base : PowerBase;
            part jug : Jug;
            part whisk : MagneticWhisk;
            part lid : Lid;

            interface heating connect base.coilOut to jug.heatIn;
            connect base.driveOut to whisk.driveIn;
            flow of Milk from jug to whisk;
        }
    }

    // ------------------------------------------------------------------
    package Parametrics {
        doc /* Engineering analysis linking power, time and temperature. */

        constraint def HeatingEnergy {
            in power : Real;
            in time : Real;
            in mass : Real;
            in deltaT : Real;
            power * time == mass * 3900 * deltaT
        }

        calc def FoamRatio {
            in rpm : Real;
            in time : Real;
            return ratio : Real = 1 + 0.0004 * rpm * time / 60;
        }

        part frotherAnalysis : Structure::MilkFrother {
            constraint heatBalance : HeatingEnergy;
            calc foam : FoamRatio;
            bind foam.ratio = foamRatio;
        }
    }

    // ------------------------------------------------------------------
    package Behavior {
        doc /* How the frother is used and how it operates. */

        part def User;

        use case def MakeFrothedMilk {
            doc /* The user prepares hot frothed milk for a drink. */
            subject frother : Structure::MilkFrother;
            actor user : User;
        }
        use case def CleanFrother {
            subject frother : Structure::MilkFrother;
            actor user : User;
        }

        action def Froth {
            action fillJug;
            action selectMode;
            action heatAndSpin;
            action serve;
            first fillJug then selectMode;
            first selectMode then heatAndSpin;
            first heatAndSpin then serve;
        }

        state def FrotherStates {
            entry; then off;
            state off;
            state heating;
            state frothing;
            state cooldown;
            transition first off accept StartPressed then heating;
            transition first heating accept TempReached then frothing;
            transition first frothing accept CycleDone then cooldown;
            transition first cooldown then off;
            transition first heating accept OverTemp then off;
        }
        attribute def StartPressed;
        attribute def TempReached;
        attribute def CycleDone;
        attribute def OverTemp;
    }

    // ------------------------------------------------------------------
    package Traceability {
        satisfy Requirements::frothQuality by Structure::MilkFrother;
        satisfy Requirements::cycleTime by Structure::MilkFrother;
        satisfy Requirements::surfaceTemp by Structure::Lid;

        verification def FrothTest {
            doc /* Measure foam volume after one cycle with 200 ml whole milk. */
            objective { verify Requirements::frothQuality; }
        }
    }
}
