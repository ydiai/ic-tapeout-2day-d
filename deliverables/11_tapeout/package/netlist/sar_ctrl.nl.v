module sar_ctrl (busy,
    clk,
    cmp,
    done,
    rst_n,
    start,
    dac,
    result);
 output busy;
 input clk;
 input cmp;
 output done;
 input rst_n;
 input start;
 output [7:0] dac;
 output [7:0] result;

 wire _000_;
 wire _001_;
 wire _002_;
 wire _003_;
 wire _004_;
 wire _005_;
 wire _006_;
 wire _007_;
 wire _008_;
 wire _009_;
 wire _010_;
 wire _011_;
 wire _012_;
 wire _013_;
 wire _014_;
 wire _015_;
 wire _016_;
 wire _017_;
 wire _018_;
 wire _019_;
 wire _020_;
 wire _021_;
 wire _022_;
 wire _023_;
 wire _024_;
 wire _025_;
 wire _026_;
 wire _027_;
 wire _028_;
 wire _029_;
 wire _030_;
 wire _031_;
 wire _032_;
 wire _033_;
 wire _034_;
 wire _035_;
 wire _036_;
 wire _037_;
 wire _038_;
 wire _039_;
 wire _040_;
 wire _041_;
 wire _042_;
 wire _043_;
 wire _044_;
 wire _045_;
 wire _046_;
 wire _047_;
 wire _048_;
 wire \bitn[0] ;
 wire \bitn[1] ;
 wire \bitn[2] ;
 wire \st[0] ;
 wire \st[1] ;
 wire net1;
 wire net2;
 wire net3;
 wire net4;
 wire net5;
 wire net6;
 wire net7;
 wire net8;
 wire net9;
 wire net10;
 wire net11;
 wire net12;
 wire net13;
 wire net14;
 wire net15;
 wire net16;
 wire net17;
 wire net18;
 wire net19;
 wire net20;
 wire net21;
 wire net22;
 wire net23;
 wire net24;
 wire net25;
 wire net26;
 wire net27;
 wire net28;
 wire clknet_0_clk;
 wire clknet_1_0__leaf_clk;
 wire clknet_1_1__leaf_clk;
 wire net29;
 wire net30;
 wire net31;
 wire net32;
 wire net33;
 wire net34;
 wire net35;
 wire net36;
 wire net37;
 wire net38;
 wire net39;
 wire net40;
 wire net41;
 wire net42;
 wire net43;
 wire net44;
 wire net45;
 wire net46;
 wire net47;
 wire net48;
 wire net49;

 sky130_fd_sc_hd__inv_2 _049_ (.A(\bitn[2] ),
    .Y(_023_));
 sky130_fd_sc_hd__inv_2 _050_ (.A(\bitn[1] ),
    .Y(_024_));
 sky130_fd_sc_hd__and2b_1 _051_ (.A_N(\st[0] ),
    .B(\st[1] ),
    .X(_025_));
 sky130_fd_sc_hd__or3b_1 _052_ (.A(\st[0] ),
    .B(\bitn[2] ),
    .C_N(\st[1] ),
    .X(_026_));
 sky130_fd_sc_hd__nor4b_1 _053_ (.A(\st[0] ),
    .B(\bitn[1] ),
    .C(net25),
    .D_N(\st[1] ),
    .Y(_027_));
 sky130_fd_sc_hd__or4b_2 _054_ (.A(\st[0] ),
    .B(\bitn[1] ),
    .C(net24),
    .D_N(\st[1] ),
    .X(_028_));
 sky130_fd_sc_hd__nor2_4 _055_ (.A(\bitn[2] ),
    .B(_028_),
    .Y(_000_));
 sky130_fd_sc_hd__o21bai_2 _056_ (.A1(\st[1] ),
    .A2(net3),
    .B1_N(\st[0] ),
    .Y(_029_));
 sky130_fd_sc_hd__a21oi_1 _057_ (.A1(_023_),
    .A2(_027_),
    .B1(_029_),
    .Y(_021_));
 sky130_fd_sc_hd__nand2_1 _058_ (.A(\st[1] ),
    .B(net24),
    .Y(_030_));
 sky130_fd_sc_hd__a22o_1 _059_ (.A1(net24),
    .A2(_029_),
    .B1(_021_),
    .B2(_030_),
    .X(_001_));
 sky130_fd_sc_hd__nand2_1 _060_ (.A(\bitn[1] ),
    .B(net24),
    .Y(_031_));
 sky130_fd_sc_hd__o21a_1 _061_ (.A1(\bitn[1] ),
    .A2(net24),
    .B1(_025_),
    .X(_032_));
 sky130_fd_sc_hd__o2bb2a_1 _062_ (.A1_N(_031_),
    .A2_N(_032_),
    .B1(\bitn[1] ),
    .B2(_021_),
    .X(_002_));
 sky130_fd_sc_hd__or3b_4 _063_ (.A(\st[0] ),
    .B(\st[1] ),
    .C_N(net3),
    .X(_033_));
 sky130_fd_sc_hd__inv_2 _064_ (.A(_033_),
    .Y(_034_));
 sky130_fd_sc_hd__o21ai_1 _065_ (.A1(_023_),
    .A2(net23),
    .B1(_033_),
    .Y(_003_));
 sky130_fd_sc_hd__o41a_1 _066_ (.A1(\bitn[2] ),
    .A2(\bitn[1] ),
    .A3(net25),
    .A4(net1),
    .B1(net5),
    .X(_035_));
 sky130_fd_sc_hd__a31o_1 _067_ (.A1(_023_),
    .A2(_024_),
    .A3(net25),
    .B1(_035_),
    .X(_036_));
 sky130_fd_sc_hd__a22o_1 _068_ (.A1(net49),
    .A2(_029_),
    .B1(_036_),
    .B2(_025_),
    .X(_004_));
 sky130_fd_sc_hd__or3_1 _069_ (.A(_024_),
    .B(net25),
    .C(_026_),
    .X(_037_));
 sky130_fd_sc_hd__or4b_1 _070_ (.A(\bitn[2] ),
    .B(\bitn[1] ),
    .C(net1),
    .D_N(net25),
    .X(_038_));
 sky130_fd_sc_hd__a21o_1 _071_ (.A1(_025_),
    .A2(_038_),
    .B1(_029_),
    .X(_039_));
 sky130_fd_sc_hd__a21bo_1 _072_ (.A1(net43),
    .A2(_039_),
    .B1_N(_037_),
    .X(_005_));
 sky130_fd_sc_hd__o41a_1 _073_ (.A1(_024_),
    .A2(net24),
    .A3(net1),
    .A4(_026_),
    .B1(_033_),
    .X(_040_));
 sky130_fd_sc_hd__a2bb2o_1 _074_ (.A1_N(_026_),
    .A2_N(_031_),
    .B1(_040_),
    .B2(net46),
    .X(_006_));
 sky130_fd_sc_hd__nand3b_1 _075_ (.A_N(\st[0] ),
    .B(\st[1] ),
    .C(\bitn[2] ),
    .Y(_041_));
 sky130_fd_sc_hd__or3_1 _076_ (.A(net1),
    .B(_026_),
    .C(_031_),
    .X(_042_));
 sky130_fd_sc_hd__a32o_1 _077_ (.A1(net48),
    .A2(_033_),
    .A3(_042_),
    .B1(net22),
    .B2(\bitn[2] ),
    .X(_007_));
 sky130_fd_sc_hd__o311a_1 _078_ (.A1(_023_),
    .A2(net1),
    .A3(_028_),
    .B1(_033_),
    .C1(net9),
    .X(_043_));
 sky130_fd_sc_hd__a41o_1 _079_ (.A1(\bitn[2] ),
    .A2(_024_),
    .A3(net24),
    .A4(_025_),
    .B1(_043_),
    .X(_008_));
 sky130_fd_sc_hd__nor3_1 _080_ (.A(_024_),
    .B(net24),
    .C(_041_),
    .Y(_044_));
 sky130_fd_sc_hd__or4b_1 _081_ (.A(\bitn[1] ),
    .B(net1),
    .C(_041_),
    .D_N(net24),
    .X(_045_));
 sky130_fd_sc_hd__a31o_1 _082_ (.A1(net47),
    .A2(_033_),
    .A3(_045_),
    .B1(_044_),
    .X(_009_));
 sky130_fd_sc_hd__o41a_1 _083_ (.A1(_024_),
    .A2(net24),
    .A3(net1),
    .A4(_041_),
    .B1(_033_),
    .X(_046_));
 sky130_fd_sc_hd__a2bb2o_1 _084_ (.A1_N(_031_),
    .A2_N(_041_),
    .B1(_046_),
    .B2(net45),
    .X(_010_));
 sky130_fd_sc_hd__o31a_1 _085_ (.A1(_023_),
    .A2(net1),
    .A3(_031_),
    .B1(net12),
    .X(_047_));
 sky130_fd_sc_hd__and2b_1 _086_ (.A_N(_025_),
    .B(net12),
    .X(_048_));
 sky130_fd_sc_hd__or3_1 _087_ (.A(_034_),
    .B(_047_),
    .C(_048_),
    .X(_011_));
 sky130_fd_sc_hd__mux2_1 _088_ (.A0(net41),
    .A1(_035_),
    .S(_000_),
    .X(_012_));
 sky130_fd_sc_hd__mux2_1 _089_ (.A0(net29),
    .A1(net6),
    .S(_000_),
    .X(_013_));
 sky130_fd_sc_hd__mux2_1 _090_ (.A0(net33),
    .A1(net7),
    .S(_000_),
    .X(_014_));
 sky130_fd_sc_hd__mux2_1 _091_ (.A0(net35),
    .A1(net8),
    .S(_000_),
    .X(_015_));
 sky130_fd_sc_hd__mux2_1 _092_ (.A0(net39),
    .A1(net9),
    .S(_000_),
    .X(_016_));
 sky130_fd_sc_hd__mux2_1 _093_ (.A0(net37),
    .A1(net10),
    .S(_000_),
    .X(_017_));
 sky130_fd_sc_hd__mux2_1 _094_ (.A0(net31),
    .A1(net11),
    .S(_000_),
    .X(_018_));
 sky130_fd_sc_hd__mux2_1 _095_ (.A0(net42),
    .A1(_047_),
    .S(_000_),
    .X(_019_));
 sky130_fd_sc_hd__o21ba_1 _096_ (.A1(net44),
    .A2(_034_),
    .B1_N(_000_),
    .X(_020_));
 sky130_fd_sc_hd__and2b_1 _097_ (.A_N(\st[1] ),
    .B(\st[0] ),
    .X(_022_));
 sky130_fd_sc_hd__dfstp_1 _098_ (.CLK(clknet_1_1__leaf_clk),
    .D(_001_),
    .SET_B(net27),
    .Q(\bitn[0] ));
 sky130_fd_sc_hd__dfstp_2 _099_ (.CLK(clknet_1_0__leaf_clk),
    .D(_002_),
    .SET_B(net26),
    .Q(\bitn[1] ));
 sky130_fd_sc_hd__dfstp_2 _100_ (.CLK(clknet_1_0__leaf_clk),
    .D(_003_),
    .SET_B(net26),
    .Q(\bitn[2] ));
 sky130_fd_sc_hd__dfrtp_1 _101_ (.CLK(clknet_1_0__leaf_clk),
    .D(_004_),
    .RESET_B(net26),
    .Q(net5));
 sky130_fd_sc_hd__dfrtp_1 _102_ (.CLK(clknet_1_1__leaf_clk),
    .D(_005_),
    .RESET_B(net27),
    .Q(net6));
 sky130_fd_sc_hd__dfrtp_1 _103_ (.CLK(clknet_1_0__leaf_clk),
    .D(_006_),
    .RESET_B(net26),
    .Q(net7));
 sky130_fd_sc_hd__dfrtp_1 _104_ (.CLK(clknet_1_0__leaf_clk),
    .D(_007_),
    .RESET_B(net26),
    .Q(net8));
 sky130_fd_sc_hd__dfrtp_1 _105_ (.CLK(clknet_1_1__leaf_clk),
    .D(_008_),
    .RESET_B(net27),
    .Q(net9));
 sky130_fd_sc_hd__dfrtp_1 _106_ (.CLK(clknet_1_1__leaf_clk),
    .D(_009_),
    .RESET_B(net27),
    .Q(net10));
 sky130_fd_sc_hd__dfrtp_1 _107_ (.CLK(clknet_1_1__leaf_clk),
    .D(_010_),
    .RESET_B(net27),
    .Q(net11));
 sky130_fd_sc_hd__dfrtp_1 _108_ (.CLK(clknet_1_1__leaf_clk),
    .D(_011_),
    .RESET_B(net26),
    .Q(net12));
 sky130_fd_sc_hd__dfrtp_1 _109_ (.CLK(clknet_1_0__leaf_clk),
    .D(_012_),
    .RESET_B(net26),
    .Q(net14));
 sky130_fd_sc_hd__dfrtp_1 _110_ (.CLK(clknet_1_1__leaf_clk),
    .D(net30),
    .RESET_B(net27),
    .Q(net15));
 sky130_fd_sc_hd__dfrtp_1 _111_ (.CLK(clknet_1_0__leaf_clk),
    .D(net34),
    .RESET_B(net26),
    .Q(net16));
 sky130_fd_sc_hd__dfrtp_1 _112_ (.CLK(clknet_1_0__leaf_clk),
    .D(net36),
    .RESET_B(net28),
    .Q(net17));
 sky130_fd_sc_hd__dfrtp_1 _113_ (.CLK(clknet_1_1__leaf_clk),
    .D(net40),
    .RESET_B(net27),
    .Q(net18));
 sky130_fd_sc_hd__dfrtp_1 _114_ (.CLK(clknet_1_1__leaf_clk),
    .D(net38),
    .RESET_B(net27),
    .Q(net19));
 sky130_fd_sc_hd__dfrtp_1 _115_ (.CLK(clknet_1_1__leaf_clk),
    .D(net32),
    .RESET_B(net27),
    .Q(net20));
 sky130_fd_sc_hd__dfrtp_1 _116_ (.CLK(clknet_1_0__leaf_clk),
    .D(_019_),
    .RESET_B(net26),
    .Q(net21));
 sky130_fd_sc_hd__dfrtp_1 _117_ (.CLK(clknet_1_1__leaf_clk),
    .D(_000_),
    .RESET_B(net27),
    .Q(net13));
 sky130_fd_sc_hd__dfrtp_1 _118_ (.CLK(clknet_1_0__leaf_clk),
    .D(_020_),
    .RESET_B(net26),
    .Q(net4));
 sky130_fd_sc_hd__dfrtp_2 _119_ (.CLK(clknet_1_0__leaf_clk),
    .D(_021_),
    .RESET_B(net28),
    .Q(\st[0] ));
 sky130_fd_sc_hd__dfrtp_4 _120_ (.CLK(clknet_1_1__leaf_clk),
    .D(_022_),
    .RESET_B(net28),
    .Q(\st[1] ));
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_0_Right_0 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_1_Right_1 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_2_Right_2 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_3_Right_3 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_4_Right_4 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_5_Right_5 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_6_Right_6 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_7_Right_7 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_8_Right_8 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_9_Right_9 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_10_Right_10 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_11_Right_11 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_12_Right_12 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_13_Right_13 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_14_Right_14 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_15_Right_15 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_16_Right_16 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_17_Right_17 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_18_Right_18 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_19_Right_19 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_0_Left_20 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_1_Left_21 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_2_Left_22 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_3_Left_23 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_4_Left_24 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_5_Left_25 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_6_Left_26 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_7_Left_27 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_8_Left_28 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_9_Left_29 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_10_Left_30 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_11_Left_31 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_12_Left_32 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_13_Left_33 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_14_Left_34 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_15_Left_35 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_16_Left_36 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_17_Left_37 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_18_Left_38 ();
 sky130_fd_sc_hd__decap_3 PHY_EDGE_ROW_19_Left_39 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_0_40 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_0_41 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_0_42 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_0_43 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_1_44 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_1_45 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_2_46 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_2_47 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_3_48 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_3_49 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_4_50 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_4_51 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_5_52 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_5_53 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_6_54 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_6_55 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_7_56 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_7_57 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_8_58 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_8_59 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_9_60 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_9_61 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_10_62 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_10_63 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_11_64 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_11_65 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_12_66 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_12_67 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_13_68 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_13_69 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_14_70 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_14_71 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_15_72 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_15_73 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_16_74 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_16_75 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_17_76 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_17_77 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_18_78 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_18_79 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_19_80 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_19_81 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_19_82 ();
 sky130_fd_sc_hd__tapvpwrvgnd_1 TAP_TAPCELL_ROW_19_83 ();
 sky130_fd_sc_hd__clkbuf_2 input1 (.A(cmp),
    .X(net1));
 sky130_fd_sc_hd__clkbuf_1 input2 (.A(rst_n),
    .X(net2));
 sky130_fd_sc_hd__buf_1 input3 (.A(start),
    .X(net3));
 sky130_fd_sc_hd__buf_2 output4 (.A(net4),
    .X(busy));
 sky130_fd_sc_hd__buf_2 output5 (.A(net5),
    .X(dac[0]));
 sky130_fd_sc_hd__buf_2 output6 (.A(net6),
    .X(dac[1]));
 sky130_fd_sc_hd__buf_2 output7 (.A(net7),
    .X(dac[2]));
 sky130_fd_sc_hd__buf_2 output8 (.A(net8),
    .X(dac[3]));
 sky130_fd_sc_hd__buf_2 output9 (.A(net9),
    .X(dac[4]));
 sky130_fd_sc_hd__buf_2 output10 (.A(net10),
    .X(dac[5]));
 sky130_fd_sc_hd__buf_2 output11 (.A(net11),
    .X(dac[6]));
 sky130_fd_sc_hd__buf_2 output12 (.A(net12),
    .X(dac[7]));
 sky130_fd_sc_hd__buf_2 output13 (.A(net13),
    .X(done));
 sky130_fd_sc_hd__buf_2 output14 (.A(net14),
    .X(result[0]));
 sky130_fd_sc_hd__buf_2 output15 (.A(net15),
    .X(result[1]));
 sky130_fd_sc_hd__buf_2 output16 (.A(net16),
    .X(result[2]));
 sky130_fd_sc_hd__buf_2 output17 (.A(net17),
    .X(result[3]));
 sky130_fd_sc_hd__buf_2 output18 (.A(net18),
    .X(result[4]));
 sky130_fd_sc_hd__buf_2 output19 (.A(net19),
    .X(result[5]));
 sky130_fd_sc_hd__buf_2 output20 (.A(net20),
    .X(result[6]));
 sky130_fd_sc_hd__buf_2 output21 (.A(net21),
    .X(result[7]));
 sky130_fd_sc_hd__clkbuf_1 max_cap22 (.A(net23),
    .X(net22));
 sky130_fd_sc_hd__clkbuf_1 max_cap23 (.A(_027_),
    .X(net23));
 sky130_fd_sc_hd__buf_2 fanout24 (.A(\bitn[0] ),
    .X(net24));
 sky130_fd_sc_hd__buf_1 fanout25 (.A(\bitn[0] ),
    .X(net25));
 sky130_fd_sc_hd__clkbuf_4 fanout26 (.A(net28),
    .X(net26));
 sky130_fd_sc_hd__clkbuf_4 fanout27 (.A(net28),
    .X(net27));
 sky130_fd_sc_hd__clkbuf_2 fanout28 (.A(net2),
    .X(net28));
 sky130_fd_sc_hd__clkbuf_16 clkbuf_0_clk (.A(clk),
    .X(clknet_0_clk));
 sky130_fd_sc_hd__clkbuf_16 clkbuf_1_0__f_clk (.A(clknet_0_clk),
    .X(clknet_1_0__leaf_clk));
 sky130_fd_sc_hd__clkbuf_16 clkbuf_1_1__f_clk (.A(clknet_0_clk),
    .X(clknet_1_1__leaf_clk));
 sky130_fd_sc_hd__clkbuf_4 clkload0 (.A(clknet_1_0__leaf_clk));
 sky130_fd_sc_hd__dlygate4sd3_1 hold1 (.A(net15),
    .X(net29));
 sky130_fd_sc_hd__dlygate4sd3_1 hold2 (.A(_013_),
    .X(net30));
 sky130_fd_sc_hd__dlygate4sd3_1 hold3 (.A(net20),
    .X(net31));
 sky130_fd_sc_hd__dlygate4sd3_1 hold4 (.A(_018_),
    .X(net32));
 sky130_fd_sc_hd__dlygate4sd3_1 hold5 (.A(net16),
    .X(net33));
 sky130_fd_sc_hd__dlygate4sd3_1 hold6 (.A(_014_),
    .X(net34));
 sky130_fd_sc_hd__dlygate4sd3_1 hold7 (.A(net17),
    .X(net35));
 sky130_fd_sc_hd__dlygate4sd3_1 hold8 (.A(_015_),
    .X(net36));
 sky130_fd_sc_hd__dlygate4sd3_1 hold9 (.A(net19),
    .X(net37));
 sky130_fd_sc_hd__dlygate4sd3_1 hold10 (.A(_017_),
    .X(net38));
 sky130_fd_sc_hd__dlygate4sd3_1 hold11 (.A(net18),
    .X(net39));
 sky130_fd_sc_hd__dlygate4sd3_1 hold12 (.A(_016_),
    .X(net40));
 sky130_fd_sc_hd__dlygate4sd3_1 hold13 (.A(net14),
    .X(net41));
 sky130_fd_sc_hd__dlygate4sd3_1 hold14 (.A(net21),
    .X(net42));
 sky130_fd_sc_hd__dlygate4sd3_1 hold15 (.A(net6),
    .X(net43));
 sky130_fd_sc_hd__dlygate4sd3_1 hold16 (.A(net4),
    .X(net44));
 sky130_fd_sc_hd__dlygate4sd3_1 hold17 (.A(net11),
    .X(net45));
 sky130_fd_sc_hd__dlygate4sd3_1 hold18 (.A(net7),
    .X(net46));
 sky130_fd_sc_hd__dlygate4sd3_1 hold19 (.A(net10),
    .X(net47));
 sky130_fd_sc_hd__dlygate4sd3_1 hold20 (.A(net8),
    .X(net48));
 sky130_fd_sc_hd__dlygate4sd3_1 hold21 (.A(net5),
    .X(net49));
 sky130_ef_sc_hd__decap_12 FILLER_0_3 ();
 sky130_ef_sc_hd__decap_12 FILLER_0_15 ();
 sky130_fd_sc_hd__fill_1 FILLER_0_27 ();
 sky130_ef_sc_hd__decap_12 FILLER_0_29 ();
 sky130_fd_sc_hd__decap_4 FILLER_0_41 ();
 sky130_fd_sc_hd__decap_3 FILLER_0_49 ();
 sky130_fd_sc_hd__fill_2 FILLER_0_57 ();
 sky130_fd_sc_hd__decap_6 FILLER_0_63 ();
 sky130_fd_sc_hd__fill_1 FILLER_0_69 ();
 sky130_fd_sc_hd__fill_1 FILLER_0_83 ();
 sky130_fd_sc_hd__decap_8 FILLER_0_97 ();
 sky130_fd_sc_hd__fill_1 FILLER_0_105 ();
 sky130_fd_sc_hd__fill_1 FILLER_0_113 ();
 sky130_ef_sc_hd__decap_12 FILLER_1_3 ();
 sky130_ef_sc_hd__decap_12 FILLER_1_15 ();
 sky130_fd_sc_hd__decap_4 FILLER_1_27 ();
 sky130_fd_sc_hd__decap_4 FILLER_1_51 ();
 sky130_fd_sc_hd__fill_1 FILLER_1_55 ();
 sky130_fd_sc_hd__decap_4 FILLER_1_63 ();
 sky130_fd_sc_hd__fill_1 FILLER_1_67 ();
 sky130_fd_sc_hd__decap_6 FILLER_1_96 ();
 sky130_fd_sc_hd__fill_1 FILLER_1_102 ();
 sky130_fd_sc_hd__fill_1 FILLER_1_111 ();
 sky130_ef_sc_hd__decap_12 FILLER_2_3 ();
 sky130_ef_sc_hd__decap_12 FILLER_2_15 ();
 sky130_fd_sc_hd__fill_1 FILLER_2_27 ();
 sky130_fd_sc_hd__fill_2 FILLER_2_38 ();
 sky130_fd_sc_hd__decap_4 FILLER_2_80 ();
 sky130_ef_sc_hd__decap_12 FILLER_2_85 ();
 sky130_ef_sc_hd__decap_12 FILLER_3_3 ();
 sky130_fd_sc_hd__fill_2 FILLER_3_35 ();
 sky130_fd_sc_hd__fill_2 FILLER_3_45 ();
 sky130_fd_sc_hd__fill_1 FILLER_3_55 ();
 sky130_fd_sc_hd__decap_6 FILLER_3_68 ();
 sky130_fd_sc_hd__fill_1 FILLER_3_74 ();
 sky130_fd_sc_hd__fill_1 FILLER_3_83 ();
 sky130_ef_sc_hd__decap_12 FILLER_4_3 ();
 sky130_ef_sc_hd__decap_12 FILLER_4_15 ();
 sky130_fd_sc_hd__fill_1 FILLER_4_27 ();
 sky130_fd_sc_hd__decap_4 FILLER_4_29 ();
 sky130_fd_sc_hd__fill_1 FILLER_4_33 ();
 sky130_fd_sc_hd__decap_3 FILLER_4_42 ();
 sky130_fd_sc_hd__decap_8 FILLER_4_55 ();
 sky130_fd_sc_hd__fill_1 FILLER_4_63 ();
 sky130_ef_sc_hd__decap_12 FILLER_4_72 ();
 sky130_fd_sc_hd__decap_3 FILLER_4_114 ();
 sky130_fd_sc_hd__decap_3 FILLER_5_3 ();
 sky130_fd_sc_hd__fill_2 FILLER_5_15 ();
 sky130_fd_sc_hd__decap_6 FILLER_5_25 ();
 sky130_ef_sc_hd__decap_12 FILLER_5_39 ();
 sky130_fd_sc_hd__decap_4 FILLER_5_51 ();
 sky130_fd_sc_hd__fill_1 FILLER_5_55 ();
 sky130_ef_sc_hd__decap_12 FILLER_5_57 ();
 sky130_fd_sc_hd__fill_1 FILLER_5_69 ();
 sky130_fd_sc_hd__fill_1 FILLER_5_79 ();
 sky130_fd_sc_hd__decap_6 FILLER_5_87 ();
 sky130_fd_sc_hd__fill_1 FILLER_5_93 ();
 sky130_fd_sc_hd__fill_2 FILLER_5_102 ();
 sky130_fd_sc_hd__decap_4 FILLER_6_23 ();
 sky130_fd_sc_hd__fill_1 FILLER_6_27 ();
 sky130_fd_sc_hd__decap_4 FILLER_6_37 ();
 sky130_fd_sc_hd__fill_1 FILLER_6_41 ();
 sky130_fd_sc_hd__decap_6 FILLER_6_51 ();
 sky130_ef_sc_hd__decap_12 FILLER_6_60 ();
 sky130_fd_sc_hd__decap_3 FILLER_6_72 ();
 sky130_fd_sc_hd__fill_1 FILLER_6_83 ();
 sky130_fd_sc_hd__decap_3 FILLER_6_89 ();
 sky130_fd_sc_hd__fill_1 FILLER_6_112 ();
 sky130_fd_sc_hd__decap_3 FILLER_7_3 ();
 sky130_fd_sc_hd__fill_1 FILLER_7_14 ();
 sky130_fd_sc_hd__fill_2 FILLER_7_63 ();
 sky130_fd_sc_hd__decap_6 FILLER_7_68 ();
 sky130_fd_sc_hd__decap_6 FILLER_7_94 ();
 sky130_fd_sc_hd__fill_1 FILLER_7_100 ();
 sky130_fd_sc_hd__decap_3 FILLER_7_109 ();
 sky130_ef_sc_hd__decap_12 FILLER_8_11 ();
 sky130_fd_sc_hd__decap_4 FILLER_8_23 ();
 sky130_fd_sc_hd__fill_1 FILLER_8_27 ();
 sky130_ef_sc_hd__decap_12 FILLER_8_29 ();
 sky130_fd_sc_hd__decap_4 FILLER_8_41 ();
 sky130_fd_sc_hd__fill_1 FILLER_8_45 ();
 sky130_ef_sc_hd__decap_12 FILLER_8_54 ();
 sky130_fd_sc_hd__fill_1 FILLER_8_66 ();
 sky130_fd_sc_hd__fill_1 FILLER_8_83 ();
 sky130_fd_sc_hd__fill_1 FILLER_8_85 ();
 sky130_fd_sc_hd__fill_2 FILLER_8_115 ();
 sky130_ef_sc_hd__decap_12 FILLER_9_3 ();
 sky130_fd_sc_hd__decap_8 FILLER_9_15 ();
 sky130_fd_sc_hd__fill_2 FILLER_9_23 ();
 sky130_fd_sc_hd__decap_8 FILLER_9_31 ();
 sky130_fd_sc_hd__fill_2 FILLER_9_39 ();
 sky130_fd_sc_hd__decap_8 FILLER_9_46 ();
 sky130_fd_sc_hd__fill_2 FILLER_9_54 ();
 sky130_ef_sc_hd__decap_12 FILLER_9_86 ();
 sky130_ef_sc_hd__decap_12 FILLER_9_98 ();
 sky130_fd_sc_hd__fill_2 FILLER_9_110 ();
 sky130_fd_sc_hd__decap_4 FILLER_10_23 ();
 sky130_fd_sc_hd__fill_1 FILLER_10_27 ();
 sky130_ef_sc_hd__decap_12 FILLER_10_52 ();
 sky130_fd_sc_hd__decap_3 FILLER_10_64 ();
 sky130_fd_sc_hd__decap_3 FILLER_10_81 ();
 sky130_ef_sc_hd__decap_12 FILLER_10_90 ();
 sky130_fd_sc_hd__decap_8 FILLER_10_102 ();
 sky130_fd_sc_hd__decap_3 FILLER_10_110 ();
 sky130_fd_sc_hd__fill_2 FILLER_11_3 ();
 sky130_fd_sc_hd__fill_1 FILLER_11_46 ();
 sky130_fd_sc_hd__fill_2 FILLER_11_54 ();
 sky130_fd_sc_hd__decap_8 FILLER_11_60 ();
 sky130_fd_sc_hd__fill_1 FILLER_11_68 ();
 sky130_fd_sc_hd__fill_2 FILLER_11_76 ();
 sky130_fd_sc_hd__decap_4 FILLER_11_87 ();
 sky130_fd_sc_hd__decap_4 FILLER_11_99 ();
 sky130_fd_sc_hd__fill_1 FILLER_11_111 ();
 sky130_fd_sc_hd__fill_1 FILLER_11_113 ();
 sky130_fd_sc_hd__decap_3 FILLER_12_3 ();
 sky130_fd_sc_hd__fill_2 FILLER_12_14 ();
 sky130_fd_sc_hd__fill_2 FILLER_12_66 ();
 sky130_fd_sc_hd__fill_1 FILLER_12_83 ();
 sky130_fd_sc_hd__decap_4 FILLER_12_88 ();
 sky130_fd_sc_hd__fill_1 FILLER_12_112 ();
 sky130_fd_sc_hd__decap_6 FILLER_13_20 ();
 sky130_fd_sc_hd__fill_1 FILLER_13_26 ();
 sky130_fd_sc_hd__decap_4 FILLER_13_35 ();
 sky130_fd_sc_hd__fill_1 FILLER_13_39 ();
 sky130_fd_sc_hd__decap_8 FILLER_13_43 ();
 sky130_fd_sc_hd__fill_1 FILLER_13_51 ();
 sky130_fd_sc_hd__decap_8 FILLER_13_57 ();
 sky130_fd_sc_hd__decap_3 FILLER_13_65 ();
 sky130_fd_sc_hd__decap_8 FILLER_13_82 ();
 sky130_fd_sc_hd__fill_2 FILLER_13_90 ();
 sky130_fd_sc_hd__decap_4 FILLER_14_23 ();
 sky130_fd_sc_hd__fill_1 FILLER_14_27 ();
 sky130_ef_sc_hd__decap_12 FILLER_14_29 ();
 sky130_fd_sc_hd__decap_6 FILLER_14_41 ();
 sky130_fd_sc_hd__decap_8 FILLER_14_54 ();
 sky130_fd_sc_hd__decap_3 FILLER_14_62 ();
 sky130_ef_sc_hd__decap_12 FILLER_14_68 ();
 sky130_fd_sc_hd__decap_4 FILLER_14_80 ();
 sky130_ef_sc_hd__decap_12 FILLER_14_85 ();
 sky130_fd_sc_hd__decap_3 FILLER_14_114 ();
 sky130_ef_sc_hd__decap_12 FILLER_15_3 ();
 sky130_fd_sc_hd__decap_4 FILLER_15_15 ();
 sky130_fd_sc_hd__decap_4 FILLER_15_27 ();
 sky130_fd_sc_hd__decap_4 FILLER_15_51 ();
 sky130_fd_sc_hd__fill_1 FILLER_15_55 ();
 sky130_fd_sc_hd__fill_1 FILLER_15_72 ();
 sky130_fd_sc_hd__decap_8 FILLER_15_96 ();
 sky130_fd_sc_hd__decap_4 FILLER_15_113 ();
 sky130_ef_sc_hd__decap_12 FILLER_16_3 ();
 sky130_ef_sc_hd__decap_12 FILLER_16_15 ();
 sky130_fd_sc_hd__fill_1 FILLER_16_27 ();
 sky130_fd_sc_hd__decap_8 FILLER_16_29 ();
 sky130_fd_sc_hd__decap_3 FILLER_16_37 ();
 sky130_fd_sc_hd__fill_2 FILLER_16_82 ();
 sky130_ef_sc_hd__decap_12 FILLER_16_85 ();
 sky130_ef_sc_hd__decap_12 FILLER_16_97 ();
 sky130_fd_sc_hd__decap_8 FILLER_16_109 ();
 sky130_ef_sc_hd__decap_12 FILLER_17_3 ();
 sky130_ef_sc_hd__decap_12 FILLER_17_15 ();
 sky130_ef_sc_hd__decap_12 FILLER_17_27 ();
 sky130_ef_sc_hd__decap_12 FILLER_17_39 ();
 sky130_fd_sc_hd__decap_4 FILLER_17_51 ();
 sky130_fd_sc_hd__fill_1 FILLER_17_55 ();
 sky130_fd_sc_hd__decap_4 FILLER_17_57 ();
 sky130_fd_sc_hd__fill_1 FILLER_17_61 ();
 sky130_fd_sc_hd__decap_6 FILLER_17_66 ();
 sky130_ef_sc_hd__decap_12 FILLER_17_78 ();
 sky130_ef_sc_hd__decap_12 FILLER_17_90 ();
 sky130_fd_sc_hd__decap_8 FILLER_17_102 ();
 sky130_fd_sc_hd__fill_2 FILLER_17_110 ();
 sky130_fd_sc_hd__decap_4 FILLER_17_113 ();
 sky130_ef_sc_hd__decap_12 FILLER_18_3 ();
 sky130_ef_sc_hd__decap_12 FILLER_18_15 ();
 sky130_fd_sc_hd__fill_1 FILLER_18_27 ();
 sky130_ef_sc_hd__decap_12 FILLER_18_29 ();
 sky130_ef_sc_hd__decap_12 FILLER_18_41 ();
 sky130_ef_sc_hd__decap_12 FILLER_18_53 ();
 sky130_ef_sc_hd__decap_12 FILLER_18_65 ();
 sky130_fd_sc_hd__decap_6 FILLER_18_77 ();
 sky130_fd_sc_hd__fill_1 FILLER_18_83 ();
 sky130_ef_sc_hd__decap_12 FILLER_18_85 ();
 sky130_ef_sc_hd__decap_12 FILLER_18_97 ();
 sky130_fd_sc_hd__decap_8 FILLER_18_109 ();
 sky130_ef_sc_hd__decap_12 FILLER_19_3 ();
 sky130_ef_sc_hd__decap_12 FILLER_19_15 ();
 sky130_fd_sc_hd__fill_1 FILLER_19_27 ();
 sky130_ef_sc_hd__decap_12 FILLER_19_29 ();
 sky130_fd_sc_hd__decap_8 FILLER_19_41 ();
 sky130_fd_sc_hd__decap_3 FILLER_19_49 ();
 sky130_ef_sc_hd__decap_12 FILLER_19_57 ();
 sky130_ef_sc_hd__decap_12 FILLER_19_69 ();
 sky130_fd_sc_hd__decap_3 FILLER_19_81 ();
 sky130_ef_sc_hd__decap_12 FILLER_19_85 ();
 sky130_ef_sc_hd__decap_12 FILLER_19_97 ();
 sky130_fd_sc_hd__decap_3 FILLER_19_109 ();
 sky130_fd_sc_hd__decap_4 FILLER_19_113 ();
endmodule
