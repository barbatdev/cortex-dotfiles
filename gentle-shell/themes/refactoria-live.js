// RefactorIA Live. The scene is the state of the conversation:
//   beard  = identity: always there, moved only by the wind;
//   graph  = the context: its size is the tokens held, its shape how full the
//            window is; a compaction folds it into its root and rebuilds it clean;
//   wind   = the work: one wind moves the beard, the dust and the motes of light
//            it carries off the beard; it picks up while tokens come in;
//   spark  = the one amber accent (DS: about 2% of any piece);
//   motto  = the signature, typed once.
// DS rules: violet-black and quiet, nothing bounces or spins, light carries the feedback.
// Engine note: translucent paths that overlap show their bounding boxes in the app,
// so the beard is one path, the edges are one path, and everything else is
// rects, circles and glows.
const DEMO = false;   // install.sh --demo builds a copy with true: it plays every state in 60 s
const VIOLET = '#7127ff', VLIGHT = '#a477ff', LAV = '#c7a6ff', SPARK = '#ffb547', INK = '#f2effa';
const MOTTO = '> Modernize with engineering judgment. No hype.', ACCENT_AT = 40;
const expo = k => k >= 1 ? 1 : 1 - Math.pow(2, -10 * k);

// The beard mark, flattened from refactoria-mark-light.svg (height 1, width .777).
const BEARD = [0.0562,0.0208,0.0492,0.0341,0.0432,0.0484,0.0384,0.0633,0.0348,0.0787,0.0337,0.0853,0.033,0.0916,0.0327,0.0988,0.0327,0.108,0.0329,0.1195,0.0339,0.1297,0.0357,0.1407,0.0386,0.1545,0.0389,0.1561,0.0385,0.1564,0.0368,0.1553,0.0335,0.1525,0.0306,0.1499,0.0271,0.1465,0.0233,0.1427,0.0197,0.139,0.0118,0.1305,0.0123,0.1415,0.0149,0.1617,0.0204,0.182,0.0288,0.2025,0.0401,0.2232,0.0425,0.2271,0.0443,0.2303,0.0455,0.2326,0.0458,0.2335,0.0432,0.2332,0.0373,0.2315,0.0299,0.2292,0.0226,0.2266,0.0199,0.2256,0.0176,0.2249,0.0159,0.2245,0.0152,0.2245,0.0155,0.2266,0.0173,0.231,0.0199,0.2367,0.023,0.2424,0.03,0.2527,0.0385,0.2627,0.0484,0.2722,0.0593,0.2807,0.067,0.2862,0.0612,0.2928,0.0482,0.3097,0.0375,0.3281,0.0295,0.3473,0.0246,0.3665,0.0235,0.3753,0.0231,0.3856,0.0232,0.3961,0.024,0.406,0.0258,0.417,0.0285,0.4297,0.031,0.44,0.0325,0.4438,0.0328,0.443,0.0332,0.4412,0.0338,0.4386,0.0345,0.4355,0.037,0.4253,0.0406,0.414,0.0447,0.4029,0.0489,0.3934,0.0529,0.3857,0.0568,0.3787,0.06,0.3738,0.0616,0.3722,0.0617,0.3728,0.0616,0.3742,0.0613,0.3762,0.061,0.3786,0.0592,0.3917,0.0575,0.4079,0.056,0.4252,0.055,0.4415,0.0532,0.4687,0.0506,0.4893,0.0464,0.5066,0.04,0.5241,0.039,0.5268,0.0383,0.529,0.0379,0.5305,0.038,0.531,0.0421,0.5289,0.0494,0.5238,0.0576,0.5173,0.0644,0.5114,0.0681,0.5079,0.0705,0.5058,0.0716,0.5053,0.0717,0.506,0.0701,0.5128,0.0681,0.5228,0.0662,0.5332,0.0649,0.5414,0.0641,0.5542,0.0642,0.5698,0.0652,0.5848,0.0669,0.5958,0.0694,0.6041,0.0728,0.6138,0.0759,0.6217,0.0776,0.6247,0.0778,0.6239,0.0782,0.622,0.0786,0.6192,0.079,0.6159,0.0807,0.6059,0.0831,0.5963,0.0863,0.5873,0.0902,0.5788,0.0922,0.575,0.094,0.5719,0.0954,0.5698,0.096,0.569,0.0963,0.5696,0.0967,0.5713,0.0971,0.5737,0.0974,0.5767,0.0985,0.5869,0.1,0.5983,0.1018,0.6105,0.104,0.6229,0.1067,0.6384,0.1083,0.6514,0.1091,0.6655,0.1095,0.6845,0.1099,0.7035,0.1109,0.717,0.1126,0.7278,0.1155,0.7385,0.1165,0.7419,0.1175,0.7445,0.1181,0.7463,0.1185,0.7469,0.1189,0.7458,0.1198,0.7432,0.1211,0.7395,0.1225,0.735,0.1257,0.7261,0.1296,0.717,0.1338,0.7085,0.1378,0.7017,0.1405,0.6977,0.1412,0.7016,0.1415,0.7037,0.1417,0.7064,0.1418,0.7095,0.1419,0.7125,0.1422,0.7199,0.1432,0.7291,0.145,0.7415,0.1477,0.7585,0.1496,0.7705,0.1507,0.7794,0.1513,0.7874,0.1514,0.7965,0.1513,0.8048,0.151,0.8109,0.1503,0.8156,0.1493,0.82,0.1485,0.8229,0.1479,0.8254,0.1476,0.8272,0.1475,0.8279,0.148,0.8278,0.1491,0.8274,0.1506,0.8268,0.1523,0.826,0.1616,0.8195,0.1718,0.8095,0.1815,0.7977,0.1892,0.7856,0.1935,0.7775,0.1942,0.7961,0.1955,0.8157,0.198,0.8327,0.2018,0.8474,0.2068,0.8597,0.2097,0.8653,0.2104,0.8609,0.2116,0.8547,0.2133,0.8482,0.215,0.8431,0.2161,0.841,0.2165,0.8413,0.2167,0.8422,0.2169,0.8434,0.217,0.845,0.2175,0.8502,0.2187,0.8568,0.2203,0.8636,0.2221,0.8693,0.2232,0.8718,0.2248,0.8747,0.2265,0.8778,0.2283,0.8807,0.2325,0.8871,0.2332,0.8763,0.2342,0.8666,0.2361,0.8576,0.2387,0.8492,0.2423,0.841,0.2465,0.8325,0.2472,0.8375,0.2476,0.8402,0.248,0.8438,0.2485,0.8478,0.249,0.8518,0.2518,0.8666,0.2563,0.8811,0.2624,0.8948,0.27,0.9074,0.2754,0.9142,0.2828,0.9221,0.2899,0.929,0.2949,0.933,0.2961,0.9336,0.2967,0.9337,0.2969,0.9333,0.2967,0.9323,0.2951,0.9248,0.2936,0.9154,0.2928,0.9074,0.293,0.904,0.2934,0.9044,0.2942,0.9054,0.2953,0.9069,0.2965,0.9088,0.305,0.9205,0.3156,0.9316,0.3288,0.9427,0.3455,0.9546,0.3602,0.9646,0.37,0.9724,0.3766,0.9792,0.3816,0.9866,0.3824,0.9873,0.3838,0.9867,0.3865,0.9844,0.3911,0.9799,0.3975,0.9729,0.4033,0.9656,0.4084,0.9577,0.4131,0.9491,0.4169,0.9415,0.4169,0.9465,0.4168,0.9489,0.4165,0.9519,0.4161,0.9551,0.4156,0.958,0.4151,0.9606,0.4147,0.9627,0.4146,0.9642,0.4146,0.9649,0.4169,0.9634,0.4215,0.9589,0.4265,0.9534,0.4302,0.9487,0.4314,0.9469,0.4324,0.9454,0.4333,0.9444,0.4337,0.944,0.4336,0.9468,0.4319,0.9533,0.4294,0.961,0.4268,0.9673,0.4262,0.9687,0.4258,0.9699,0.4257,0.9707,0.4259,0.971,0.4286,0.9694,0.4335,0.9655,0.4392,0.9602,0.4447,0.9546,0.4475,0.9513,0.4507,0.9475,0.4537,0.9434,0.4563,0.9397,0.4608,0.9324,0.4652,0.9243,0.4686,0.9172,0.47,0.9132,0.4701,0.9128,0.4703,0.9125,0.4707,0.9124,0.4711,0.9126,0.4718,0.9164,0.4717,0.9246,0.4709,0.9344,0.4697,0.9428,0.4692,0.9452,0.469,0.9472,0.4689,0.9485,0.4691,0.949,0.4719,0.9473,0.4769,0.9431,0.4829,0.9373,0.4886,0.9312,0.5014,0.9145,0.5121,0.8963,0.5202,0.8775,0.5252,0.8593,0.5257,0.8569,0.5262,0.855,0.5267,0.8539,0.5271,0.8537,0.5283,0.857,0.5297,0.8635,0.5309,0.8716,0.5317,0.8794,0.5318,0.8855,0.5315,0.892,0.5307,0.8989,0.5294,0.906,0.5293,0.9071,0.5298,0.9072,0.5311,0.906,0.5335,0.9036,0.5356,0.9012,0.5379,0.8981,0.5402,0.8949,0.5422,0.8918,0.5457,0.8849,0.5492,0.8764,0.5519,0.8684,0.553,0.8632,0.5531,0.8623,0.5533,0.8617,0.5535,0.8612,0.5539,0.861,0.5547,0.8623,0.5554,0.866,0.5558,0.8715,0.556,0.8784,0.5561,0.8865,0.5581,0.884,0.5612,0.8794,0.5648,0.8723,0.5684,0.864,0.5716,0.8555,0.5749,0.844,0.5773,0.8317,0.5788,0.8181,0.5797,0.8027,0.5803,0.7838,0.5826,0.7867,0.5864,0.7929,0.5914,0.8025,0.596,0.8129,0.5989,0.821,0.5998,0.8246,0.6008,0.8289,0.6017,0.8333,0.6025,0.8374,0.6031,0.8409,0.6037,0.8438,0.6041,0.8459,0.6044,0.8467,0.6048,0.8463,0.6056,0.8447,0.6066,0.8423,0.6078,0.8393,0.6104,0.8316,0.6124,0.823,0.6139,0.8135,0.6148,0.8029,0.6155,0.7915,0.6177,0.798,0.6187,0.8012,0.6197,0.8051,0.6207,0.8091,0.6215,0.8129,0.6221,0.8162,0.6227,0.819,0.6231,0.8209,0.6234,0.8217,0.6256,0.8179,0.6294,0.8071,0.6334,0.7936,0.6363,0.7815,0.6386,0.7691,0.6398,0.7585,0.6404,0.7459,0.6405,0.7277,0.6405,0.6978,0.643,0.701,0.6467,0.7063,0.6526,0.7153,0.6595,0.7263,0.6663,0.7375,0.6686,0.7412,0.6706,0.7442,0.672,0.7462,0.6726,0.7468,0.6729,0.7452,0.6735,0.741,0.6742,0.7348,0.675,0.7274,0.6761,0.7179,0.6775,0.706,0.6791,0.6932,0.6806,0.681,0.6832,0.657,0.6847,0.6343,0.685,0.6126,0.6841,0.5915,0.6836,0.5843,0.6831,0.5781,0.6827,0.5734,0.6824,0.571,0.6821,0.5696,0.6822,0.5691,0.6826,0.5694,0.6835,0.5705,0.6884,0.5788,0.6939,0.5915,0.6988,0.6057,0.702,0.6184,0.703,0.6228,0.7039,0.6237,0.7051,0.6208,0.707,0.614,0.7094,0.6035,0.7111,0.5935,0.7121,0.5824,0.7127,0.5684,0.7129,0.5574,0.7128,0.5482,0.7123,0.5397,0.7115,0.5307,0.7109,0.5242,0.7104,0.5187,0.7102,0.5148,0.7101,0.5131,0.7108,0.5131,0.7126,0.5141,0.715,0.5158,0.7179,0.518,0.724,0.5224,0.7306,0.5266,0.7364,0.5298,0.7399,0.531,0.7402,0.5306,0.7401,0.5295,0.7396,0.5279,0.7388,0.5257,0.7357,0.5173,0.7327,0.5073,0.73,0.4971,0.728,0.4877,0.727,0.4809,0.7261,0.4718,0.7253,0.4602,0.7245,0.446,0.7232,0.4252,0.7215,0.4057,0.7194,0.3888,0.7171,0.3758,0.7168,0.3743,0.7167,0.3731,0.7168,0.3723,0.717,0.372,0.72,0.3765,0.7254,0.3871,0.7312,0.3997,0.7353,0.41,0.7369,0.4149,0.7385,0.4205,0.7399,0.4261,0.7411,0.431,0.7426,0.4383,0.7435,0.4423,0.744,0.4438,0.7444,0.4439,0.7456,0.4396,0.7476,0.43,0.7498,0.4187,0.7515,0.409,0.7538,0.3752,0.7494,0.3456,0.7382,0.3194,0.7199,0.2955,0.711,0.2862,0.7189,0.2806,0.7296,0.2722,0.7394,0.2629,0.7479,0.2529,0.7549,0.2426,0.758,0.2367,0.7607,0.231,0.7625,0.2265,0.7628,0.2244,0.7622,0.2244,0.761,0.2247,0.7593,0.2253,0.7574,0.226,0.751,0.2284,0.7427,0.231,0.7355,0.233,0.7322,0.2336,0.7325,0.2326,0.7337,0.2304,0.7355,0.2271,0.7378,0.2233,0.7449,0.2111,0.7506,0.1997,0.7551,0.1885,0.7589,0.1768,0.7616,0.1666,0.7635,0.1569,0.7646,0.1479,0.765,0.1395,0.765,0.1305,0.7619,0.1345,0.757,0.1399,0.7495,0.1474,0.7426,0.1541,0.7394,0.1567,0.7395,0.1557,0.7399,0.153,0.7406,0.1492,0.7415,0.1445,0.7439,0.1308,0.7453,0.1183,0.7457,0.1066,0.7451,0.0953,0.7428,0.0775,0.7391,0.0612,0.7339,0.0456,0.7268,0.03,0.724,0.0246,0.7214,0.0198,0.7193,0.016,0.718,0.014,0.716,0.0115,0.716,0.0245,0.7126,0.0642,0.7024,0.1009,0.6855,0.1348,0.6618,0.1659,0.6592,0.1689,0.657,0.1714,0.6555,0.1733,0.655,0.1742,0.6567,0.1749,0.6612,0.1749,0.6672,0.1745,0.6737,0.1735,0.6768,0.1729,0.6794,0.1724,0.6814,0.1721,0.6823,0.172,0.6824,0.1723,0.682,0.1732,0.6813,0.1746,0.6803,0.1762,0.6693,0.1911,0.6561,0.2052,0.6419,0.2175,0.6277,0.227,0.6255,0.2283,0.6238,0.2295,0.6228,0.2305,0.6227,0.2311,0.6268,0.2325,0.6347,0.2337,0.6438,0.2345,0.6514,0.2345,0.6595,0.2338,0.6555,0.2374,0.649,0.2426,0.6407,0.2483,0.6322,0.2534,0.625,0.2571,0.6212,0.2585,0.6165,0.2601,0.6114,0.2617,0.6066,0.263,0.5957,0.2656,0.6001,0.2692,0.6053,0.273,0.6111,0.2768,0.6162,0.2798,0.6191,0.281,0.6197,0.2811,0.6199,0.2813,0.6197,0.2816,0.6192,0.2822,0.6175,0.2828,0.6135,0.2832,0.6067,0.2834,0.5967,0.2835,0.5854,0.2834,0.5775,0.283,0.5713,0.2823,0.5653,0.2812,0.5503,0.2772,0.5362,0.2716,0.5215,0.2637,0.5046,0.2528,0.4827,0.2381,0.4673,0.2286,0.4556,0.223,0.445,0.2195,0.4388,0.2184,0.4319,0.2181,0.425,0.2185,0.4186,0.2196,0.4121,0.2217,0.4048,0.2249,0.3978,0.2284,0.3926,0.2317,0.3887,0.2347,0.3841,0.2312,0.3749,0.2254,0.3647,0.2212,0.3541,0.2187,0.3435,0.2182,0.331,0.22,0.318,0.2248,0.3016,0.234,0.279,0.249,0.2628,0.2598,0.2505,0.2673,0.2401,0.2725,0.23,0.2764,0.218,0.28,0.2075,0.2822,0.1961,0.2832,0.1815,0.2835,0.1736,0.2834,0.1668,0.2833,0.1619,0.283,0.1596,0.2827,0.1588,0.2822,0.1589,0.2815,0.1602,0.2806,0.1628,0.2792,0.1686,0.2758,0.1753,0.2713,0.1808,0.2674,0.1828,0.2654,0.1821,0.2651,0.1803,0.2647,0.1778,0.2642,0.1748,0.2636,0.1623,0.2602,0.1496,0.255,0.1374,0.2481,0.1262,0.24,0.1195,0.2345,0.1345,0.2339,0.1407,0.2335,0.1463,0.2331,0.1507,0.2325,0.1534,0.232,0.1573,0.2308,0.1506,0.2269,0.1365,0.2177,0.1236,0.2069,0.1118,0.1945,0.101,0.1804,0.099,0.1775,0.0975,0.175,0.0965,0.1732,0.0963,0.1724,0.0972,0.1723,0.0991,0.1725,0.1018,0.1729,0.105,0.1734,0.1117,0.1744,0.1178,0.1749,0.1223,0.1749,0.124,0.1742,0.1237,0.1736,0.1228,0.1725,0.1215,0.1711,0.1199,0.1695,0.114,0.1631,0.1071,0.1546,0.1002,0.1454,0.0945,0.1369,0.081,0.1115,0.0713,0.0844,0.0652,0.0558,0.0629,0.0257,0.0627,0.0204,0.0625,0.016,0.0623,0.0131,0.062,0.012,0.0614,0.0127,0.0601,0.0146,0.0583,0.0174,0.0562,0.0208];
const GAP = [0.3993,0.3233,0.4081,0.3315,0.4168,0.3385,0.4257,0.3444,0.4351,0.3495,0.4422,0.3526,0.4493,0.3554,0.4548,0.3572,0.457,0.3574,0.4568,0.3567,0.4561,0.3553,0.4551,0.3533,0.4539,0.3509,0.4527,0.3485,0.4519,0.3464,0.4514,0.345,0.4513,0.3444,0.4527,0.3448,0.4563,0.3464,0.4616,0.3488,0.4679,0.3519,0.4906,0.362,0.5122,0.3691,0.534,0.3736,0.5574,0.3759,0.5705,0.3766,0.5655,0.3789,0.5569,0.3823,0.5457,0.3861,0.534,0.3896,0.5243,0.392,0.5035,0.395,0.4837,0.3953,0.4648,0.393,0.4465,0.388,0.4325,0.3823,0.4194,0.3752,0.4073,0.367,0.3967,0.3579,0.3887,0.3502,0.3822,0.3571,0.3685,0.3693,0.3525,0.3796,0.3347,0.3877,0.3158,0.3931,0.3015,0.395,0.2852,0.3953,0.2682,0.3941,0.2515,0.3914,0.242,0.3889,0.2301,0.3853,0.2189,0.3815,0.2115,0.3786,0.2065,0.3762,0.2172,0.3761,0.2283,0.3756,0.24,0.3743,0.252,0.3723,0.2642,0.3696,0.2757,0.3663,0.2871,0.3624,0.2992,0.3574,0.3125,0.3511,0.318,0.3485,0.3225,0.3463,0.3256,0.345,0.3269,0.3445,0.3267,0.3452,0.3261,0.3467,0.325,0.3488,0.3237,0.3514,0.3202,0.358,0.3229,0.3574,0.3274,0.356,0.3331,0.3539,0.3392,0.3513,0.3451,0.3485,0.3538,0.3437,0.362,0.3381,0.3699,0.3316,0.378,0.3238,0.3821,0.3196,0.3855,0.3162,0.3878,0.3139,0.3888,0.3131,0.3897,0.3138,0.392,0.316,0.3953,0.3193,0.3993,0.3233];

// One outline for the whole mark: the moustache gap is joined to the contour by a
// slit, so the beard is a single path. Overlapping translucent paths show their
// bounding boxes in the app, so nothing else is drawn as a path over it.
const MARK = (() => {
  const area = p => { let a = 0; for (let i = 0, n = p.length; i < n; i += 2) a += p[i] * p[(i + 3) % n] - p[(i + 2) % n] * p[i + 1]; return a; };
  let gap = GAP;
  if (area(BEARD) * area(GAP) > 0) { gap = []; for (let i = GAP.length - 2; i >= 0; i -= 2) gap.push(GAP[i], GAP[i + 1]); }
  let bi = 0, gi = 0, bd = 9;
  for (let i = 0; i < BEARD.length; i += 2) for (let j = 0; j < gap.length; j += 2) {
    const dx = BEARD[i] - gap[j], dy = BEARD[i + 1] - gap[j + 1], d = dx * dx + dy * dy;
    if (d < bd) { bd = d; bi = i; gi = j; }
  }
  return BEARD.slice(0, bi + 2).concat(gap.slice(gi), gap.slice(0, gi + 2), BEARD.slice(bi));
})();

// The graph, laid out clean: layers fanning up from one root at the bottom left,
// over the sidebar and the empty margin beside the conversation.
const LAYERS = [1, 2, 3, 4, 5, 6, 7, 8, 8, 8], NODES = [];
for (let l = 0, first = 0; l < LAYERS.length; first += LAYERS[l], l++) {
  for (let k = 0; k < LAYERS[l]; k++) {
    const i = NODES.length, u = .14 + .005 * l + (LAYERS[l] > 1 ? (k / (LAYERS[l] - 1) - .5) * .04 * (LAYERS[l] - 1) : 0) + .012 * (hash(i, 1) - .5);
    let parent = -1, best = 9;
    for (let j = first - (l ? LAYERS[l - 1] : 0); j < first; j++) {
      const d = Math.abs(NODES[j].u - u);
      if (d < best) { best = d; parent = j; }
    }
    NODES.push({
      u, v: .92 - l * .088 + .012 * (hash(i, 2) - .5), layer: l, parent,
      // a second, far link: it only shows past half the context, and it crosses the others
      far: Math.floor(hash(i, 3) * i * .7), farAt: .5 + .4 * hash(i, 4),
      r: 1.3 + 1.6 * hash(i, 5), ph: hash(i, 6) * 100, x: 0, y: 0, a: 0, lit: 0, seen: -99,
    });
  }
}
const NN = NODES.length;

// What the scene reads: the app's state, or a 60 s loop of every state.
// Calm until 4 s, filling to 18 s, at the limit to 40 s, compacting to 46 s, refactored after.
const demoContext = c => c < 4 ? .1 : c < 18 ? lerp(.1, .94, (c - 4) / 14) : c < 46 ? .94 : .12;
function appState(g, t) {
  if (!DEMO) return g.app;
  const c = t % 60;
  return {
    context: demoContext(c), tokens: demoContext(c) * 200000, window: 200000,
    compacting: c >= 40 && c < 46,
    compactions: Math.floor(t / 60) + (c >= 46 ? 1 : 0),
  };
}

let last = -1, ctx = .15, size = .15, gather = 0, rebuilt = -99;
let seenC = 0, compAt = -99;
let cur = 0, nxt = 0, prog = 0, hops = 0;
let windX = 0, pulseT = 0, act = 0, lastTok = null;   // wind travelled, pulse clock, activity

// Points on the lower beard where motes of light come loose.
const TIPS = [];
for (let i = 0; i < BEARD.length; i += 2) if (BEARD[i + 1] > .6 && (i / 2) % 5 === 0) TIPS.push(BEARD[i], BEARD[i + 1]);
const ND = 90, NM = 16;


// The spark's next stop: one of the three nearest shown nodes it hasn't just visited.
function pickNext(from, t) {
  const a = NODES[from], best = [-1, -1, -1], bd = [1e12, 1e12, 1e12];
  for (let i = 0; i < NN; i++) {
    const b = NODES[i];
    if (i === from || b.a < .5 || t - b.seen < 8) continue;
    const dx = a.x - b.x, dy = a.y - b.y, d = dx * dx + dy * dy;
    for (let k = 0; k < 3; k++) if (d < bd[k]) {
      for (let m = 2; m > k; m--) { bd[m] = bd[m - 1]; best[m] = best[m - 1]; }
      bd[k] = d; best[k] = i; break;
    }
  }
  const pick = best[Math.floor(hash(hops, 7) * 3)];
  return pick >= 0 ? pick : best[0] >= 0 ? best[0] : from ? NODES[from].parent : 1;
}

// Adds the link from a toward b to the one path that holds every edge; `k` is how
// much of it is drawn, so links grow out instead of fading in.
function edge(p, a, b, bend, k) {
  if (k < .03) return;
  const ex = lerp(a.x, b.x, k), ey = lerp(a.y, b.y, k), dx = a.x - ex, dy = a.y - ey;
  p.moveTo(a.x, a.y).quadTo((a.x + ex) / 2 + dy * bend, (a.y + ey) / 2 - dx * bend, ex, ey);
}

SCENES['refactoria-live'] = {
  draw(g, t) {
    const W = g.width, H = g.height, A = appState(g, t);
    const raw = t - last, jump = last < 0 || raw < 0 || raw > 1, dt = clamp(raw, 0, .1); last = t;
    const ease = r => jump ? 1 : 1 - Math.exp(-r * dt);     // frame-rate independent; snaps after a gap

    // ---------- state
    ctx = lerp(ctx, A.context == null ? .15 : A.context, ease(1.5));
    // How much there is, apart from how full the window is: a 1M window at 11%
    // already holds 110k tokens, and the graph should show that.
    size = lerp(size, A.tokens == null ? ctx : Math.max(ctx, 1 - Math.exp(-A.tokens / 150000)), ease(1.5));
    // Activity: tokens coming in mean the agent is working; it fades in a few seconds.
    if (A.tokens != null && lastTok != null && A.tokens > lastTok && !jump) act = Math.min(1, act + .5);
    lastTok = A.tokens;
    act *= Math.exp(-dt / 5);
    if (A.compacting) compAt = t;
    if (A.compactions !== seenC) {
      // Only a compaction seen running counts: a tab switch also changes the count.
      if (A.compactions === seenC + 1 && t - compAt < 5) rebuilt = t;
      seenC = A.compactions;
    }
    gather = lerp(gather, A.compacting ? 1 : 0, ease(2));
    const since = t - rebuilt, s2 = since - 1.4;
    // the reward (glow-lg): it reaches the beard after the wave, rises in a second and fades
    const glowUp = s2 > 0 && s2 < 12 ? smoothstep(0, 1.2, s2) * Math.exp(-s2 * .45) * 1.6 : 0;

    // One wind for everything: slow gusts, stronger while the agent works, still while compacting.
    const gust = (.6 + .4 * noise(t * .11, 3)) * (1 - .7 * gather) + .35 * act;
    if (jump) { windX = t; pulseT = t; }
    windX += dt * (.5 + gust);
    pulseT += dt * (1 + 1.5 * act);

    const bh = Math.min(H * .58, W * .46), bx = W * .82 - bh * .3885, by = H * .5 - bh * .5;
    const cx = W * .82, cy = H * .5, rx = W * NODES[0].u, ry = H * NODES[0].v;

    // ---------- light
    g.glow(W * (.1 + .04 * noise(1, t * .03)), H * (.3 + .06 * noise(2, t * .025)), Math.max(W, H) * .32, VIOLET, .1 + .07 * ctx);
    g.glow(cx + W * .03 * noise(3, t * .03), cy + bh * .2 * Math.sin(t * .12), bh * .75, VIOLET, .14 + .04 * Math.sin(t * .35) + .2 * gather);
    if (glowUp > .01) g.glow(cx, cy, bh * .8, VIOLET, .3 * glowUp);
    if (since > 0 && since < 2.6) {                          // the refactor's wave: light from the root to the beard
      const k = since / 2.6, e = k * k * (3 - 2 * k);
      g.glow(lerp(rx, cx, e), lerp(ry, cy, e), H * .3, VLIGHT, .16 * Math.sin(k * Math.PI));
    }

    // ---------- dust: three depths of braille-sized dots on the wind
    const spanX = W + 40;
    for (let i = 0; i < ND; i++) {
      const d = hash(i, 21), sz = 1 + 1.8 * d;
      const x = W + 20 - (hash(i, 22) * spanX + windX * (8 + 40 * d)) % spanX;
      const y = (hash(i, 23) * H + 14 * noise(i, t * .05) + windX * (1 + 3 * d)) % H;
      const a = (.07 + .2 * d) * (.6 + .4 * Math.sin(t * (.3 + hash(i, 24)) + i));
      g.rect(x, y, sz, sz, i % 45 === 7 ? SPARK : d > .6 ? LAV : VLIGHT, a, sz / 2);
    }

    // ---------- the beard: every point leans with the wind, more the lower and
    // the further out it is; the moustache line stays put.
    const amp = bh * .028 * gust, lean = (gust - .6) * 1.4;
    const wx = (x, y) => {
      const low = smoothstep(.34, 1, y), tip = y < .34 ? smoothstep(.3, 0, y) * .45 : 0;
      return (low * low + tip) * amp * (noise(x * 3 + t * .35, y * 2.2 - t * .22) * 1.3 + .5 * Math.sin(t * .5 + y * 3) - lean);
    };
    const mark = g.path();
    for (let i = 0; i < MARK.length; i += 2) {
      const x = MARK[i], y = MARK[i + 1], px = bx + x * bh + wx(x, y), py = by + y * bh;
      i ? mark.lineTo(px, py) : mark.moveTo(px, py);
    }
    mark.close().fillGradient(180, '#e1cfff', VIOLET, .4 + .1 * ctx + .1 * glowUp);

    // motes: specks of light the wind takes off the beard and carries toward the graph
    const nt = TIPS.length / 2;
    for (let i = 0; i < NM; i++) {
      const per = 7 + 6 * hash(i, 31), u = t / per + hash(i, 32), k = u - Math.floor(u);
      const tip = Math.floor(hash(i, Math.floor(u)) * nt) * 2, tx = TIPS[tip], ty = TIPS[tip + 1];
      const far = W * (.14 + .2 * hash(i, 33)) * k * (.5 + gust);
      const x = bx + tx * bh + wx(tx, ty) - far;
      const y = by + ty * bh + 30 * k * k + 18 * noise(i * 7, t * .3) * k;
      g.circle(x, y, 1 + .8 * hash(i, 34), INK, .4 * Math.sin(Math.min(1, k * 1.15) * Math.PI) * (1 - gather));
    }

    // ---------- the graph. Its size follows the tokens held. How full the window
    // is sets its shape: a clean tree up to half, tangling from there, restless
    // and lighting amber where the spark lands past 80%. A compaction folds it
    // into its root; then it grows back layer by layer.
    const shown = .1 + .9 * size, mess = smoothstep(.5, .95, ctx), hot = smoothstep(.8, .92, ctx), fold = gather * .88;
    for (let i = 0; i < NN; i++) {
      const n = NODES[i], was = n.a;
      const grow = smoothstep(0, .3, since - n.layer * .14);
      n.a = smoothstep(0, .05, shown - i / NN) * grow * (i ? 1 - .6 * gather : 1);
      if (was < .5 && n.a >= .5 && !jump) n.lit = 1;                           // a node comes into focus
      n.x = lerp(W * n.u + (5 + 50 * mess) * noise(n.ph, t * .04) + 5 * hot * noise(n.ph, t * .7), rx, i ? fold : 0);
      n.y = lerp(H * n.v + (5 + 40 * mess) * noise(n.ph + 7, t * .04) + 5 * hot * noise(n.ph + 7, t * .7), ry, i ? fold : 0);
      n.lit *= Math.exp(-dt * 2.2);
    }
    // the root is the session: it breathes, brightens with work, and holds everything while compacting
    g.glow(NODES[0].x, NODES[0].y, 26 + 30 * gather, VIOLET, .2 + .06 * Math.sin(t * .8) + .2 * act + .3 * gather);
    const links = g.path();
    for (let i = 1; i < NN; i++) {
      const n = NODES[i];
      if (n.a < .01) continue;
      const p = NODES[n.parent];
      edge(links, p, n, -.1, n.a);
      if (n.far !== n.parent) edge(links, n, NODES[n.far], .22, n.a * NODES[n.far].a * smoothstep(n.farAt, n.farAt + .12, ctx));
      if (hash(i, 8) < .3 + .4 * ctx + .3 * act) {                             // a data pulse toward the root
        const k = (pulseT * (.2 + .2 * hash(i, 9)) + hash(i, 10)) % 1;
        g.circle(lerp(n.x, p.x, k), lerp(n.y, p.y, k), 1.5, LAV, .6 * n.a * Math.sin(k * Math.PI));
      }
    }
    links.stroke(VLIGHT, .26 * (1 - .5 * gather), 1);
    for (let i = 0; i < NN; i++) {
      const n = NODES[i];
      if (n.a < .01) continue;
      const r = i ? n.r : 3.4;
      if (n.lit > .3) g.glow(n.x, n.y, 12, hot > .5 ? SPARK : VLIGHT, .3 * n.lit * n.a);
      g.circle(n.x, n.y, r + 3, VIOLET, (.16 + .4 * n.lit) * n.a);
      g.circle(n.x, n.y, r, n.lit > .2 ? (hot > .5 ? SPARK : INK) : LAV, (.5 + .5 * n.lit) * n.a);
    }

    // ---------- the spark: hops between neighbours, quicker as the context fills
    prog += dt / (3 - 1.4 * ctx) * (1 + .6 * act);
    if (prog >= 1 || NODES[nxt].a < .3) {
      prog = 0; hops++;
      if (NODES[nxt].a >= .3) cur = nxt; else if (NODES[cur].a < .3) cur = 0;
      NODES[cur].seen = t;
      nxt = pickNext(cur, t);
    }
    const a = NODES[cur], b = NODES[nxt], e = expo(prog * 1.6), sa = 1 - .8 * gather;
    if (prog > .55) b.lit = Math.max(b.lit, 1);
    g.glow(lerp(a.x, b.x, e), lerp(a.y, b.y, e), 18, SPARK, .4 * sa);
    g.circle(lerp(a.x, b.x, e), lerp(a.y, b.y, e), 2, SPARK, sa);

    // ---------- the motto: typed once, then only the amber cursor blinks
    const sz = Math.max(11, Math.min(13, W / 100)), cw = sz * .6;
    const n = Math.floor(clamp((t - 1) / 3.2, 0, 1) * MOTTO.length), mx = W * .04, my = H * .965;
    if (n > 0) {
      const head = MOTTO.slice(0, Math.min(n, ACCENT_AT));
      g.text(mx + head.length * cw / 2, my, head, INK, .45, sz);
      if (n > ACCENT_AT) {
        const tail = MOTTO.slice(ACCENT_AT, n);
        g.text(mx + ACCENT_AT * cw + tail.length * cw / 2, my, tail, VLIGHT, .85, sz);
      }
    }
    if (t % 1.1 < .55) g.rect(mx + n * cw + 2, my + sz * .45, cw, 2, SPARK, .85);
  },
};
