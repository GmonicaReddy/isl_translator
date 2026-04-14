import React, { useEffect, useRef, useState } from "react";
import { Canvas } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";

// ─────────────────────────────────────────────────────────────────────────────
// Handshape presets — [thumb:[bx,bz,mid], finger:[bx,mid]]
// bx=forward bend, bz=thumb abduction, mid=middle joint bend
// ─────────────────────────────────────────────────────────────────────────────
const HS = {
  open:        { thumb:[0.0,-0.4,0.0],  index:[-0.1,0.0],  middle:[-0.1,0.0],  ring:[-0.1,0.0],  pinky:[-0.1,0.0]  },
  flat:        { thumb:[0.1,-0.35,0.05],index:[0.15,0.05], middle:[0.15,0.05], ring:[0.15,0.05], pinky:[0.15,0.05] },
  fist:        { thumb:[0.4,-0.12,0.25],index:[1.45,0.95], middle:[1.45,0.95], ring:[1.45,0.95], pinky:[1.45,0.95] },
  point:       { thumb:[0.4,-0.12,0.25],index:[-0.25,0.0], middle:[1.45,0.95], ring:[1.45,0.95], pinky:[1.45,0.95] },
  thumbs_up:   { thumb:[-0.95,-0.5,0.0],index:[1.45,0.95],middle:[1.45,0.95], ring:[1.45,0.95], pinky:[1.45,0.95] },
  thumbs_down: { thumb:[0.95,0.45,0.0], index:[1.45,0.95],middle:[1.45,0.95], ring:[1.45,0.95], pinky:[1.45,0.95] },
  v_shape:     { thumb:[0.4,-0.12,0.25],index:[-0.2,0.0],  middle:[-0.2,0.0],  ring:[1.45,0.95], pinky:[1.45,0.95] },
  w_shape:     { thumb:[0.4,-0.12,0.25],index:[-0.2,0.0],  middle:[-0.2,0.0],  ring:[-0.2,0.0],  pinky:[1.45,0.95] },
  pinch:       { thumb:[0.65,-0.25,0.25],index:[0.60,0.50],middle:[1.05,0.80], ring:[1.15,0.85], pinky:[1.15,0.85] },
  f_shape:     { thumb:[0.55,-0.30,0.30],index:[0.50,0.40],middle:[-0.15,0.0], ring:[-0.15,0.0], pinky:[-0.15,0.0] },
  hook:        { thumb:[0.3,-0.12,0.20], index:[0.75,0.60],middle:[1.45,0.95], ring:[1.45,0.95], pinky:[1.45,0.95] },
  pinky_up:    { thumb:[0.4,-0.12,0.25],index:[1.45,0.95], middle:[1.45,0.95], ring:[1.45,0.95], pinky:[-0.2,0.0]  },
  l_shape:     { thumb:[-0.1,-0.75,0.0],index:[-0.25,0.0], middle:[1.45,0.95], ring:[1.45,0.95], pinky:[1.45,0.95] },
  y_shape:     { thumb:[-0.5,-0.60,0.0],index:[1.45,0.95], middle:[1.45,0.95], ring:[1.45,0.95], pinky:[-0.2,0.0]  },
  crossed:     { thumb:[0.4,-0.12,0.25],index:[-0.2,0.0],  middle:[-0.25,0.0], ring:[1.45,0.95], pinky:[1.45,0.95] },
  ok_sign:     { thumb:[0.60,-0.30,0.30],index:[0.55,0.45],middle:[-0.15,0.0], ring:[-0.15,0.0], pinky:[-0.15,0.0] },
  curved:      { thumb:[0.10,-0.55,0.15],index:[0.55,0.25],middle:[0.55,0.25], ring:[0.55,0.25], pinky:[0.55,0.25] },
  h_shape:     { thumb:[0.4,-0.12,0.25],index:[-0.15,0.0], middle:[-0.15,0.0], ring:[1.45,0.95], pinky:[1.45,0.95] },
  five:        { thumb:[-0.4,-0.55,0.0],index:[-0.15,0.0], middle:[-0.15,0.0], ring:[-0.15,0.0], pinky:[-0.15,0.0] },
  bent:        { thumb:[0.3,-0.2,0.2],  index:[0.6,0.4],   middle:[0.6,0.4],   ring:[0.6,0.4],   pinky:[0.6,0.4]   },
};

// Frame → { r: right handshape, l: left handshape }
const FHS = (frame) => {
  const map = {
    // original gestures
    neutral:        {r:'open',     l:'open'},
    wave_right:     {r:'open',     l:'open'},
    wave_left:      {r:'open',     l:'open'},
    hand_to_chin:   {r:'flat',     l:'open'},
    forward:        {r:'flat',     l:'open'},
    fist_up:        {r:'fist',     l:'fist'},
    lift_up:        {r:'fist',     l:'fist'},
    shake:          {r:'fist',     l:'fist'},
    fist:           {r:'fist',     l:'open'},
    nod_down:       {r:'fist',     l:'open'},
    nod_up:         {r:'fist',     l:'open'},
    hand_up:        {r:'point',    l:'open'},
    shake_left:     {r:'v_shape',  l:'open'},
    shake_right:    {r:'v_shape',  l:'open'},
    hand_to_chest:  {r:'flat',     l:'open'},
    circle:         {r:'flat',     l:'open'},
    fist_to_chest:  {r:'fist',     l:'open'},
    circle_motion:  {r:'fist',     l:'open'},
    thumbs_up:      {r:'thumbs_up',l:'open'},
    thumbs_down:    {r:'thumbs_down',l:'open'},
    w_sign:         {r:'w_shape',  l:'open'},
    to_mouth:       {r:'w_shape',  l:'open'},
    fingers_together:{r:'pinch',   l:'open'},
    repeat:         {r:'pinch',    l:'open'},
    hands_together: {r:'flat',     l:'flat'},
    roof_shape:     {r:'flat',     l:'flat'},
    f_sign:         {r:'f_shape',  l:'open'},
    hook_index:     {r:'hook',     l:'hook'},
    twist:          {r:'hook',     l:'hook'},
    hands_up:       {r:'flat',     l:'flat'},
    chest_circle:   {r:'flat',     l:'flat'},
    hands_to_face:  {r:'open',     l:'open'},
    down_motion:    {r:'open',     l:'open'},
    point_forward:  {r:'point',    l:'open'},

    // new frames
    point_self:     {r:'point',    l:'open'},
    arc_right:      {r:'point',    l:'open'},
    point_right:    {r:'point',    l:'open'},
    sweep_arc:      {r:'point',    l:'open'},
    h_tap:          {r:'h_shape',  l:'h_shape'},
    h_tap2:         {r:'h_shape',  l:'h_shape'},
    palms_up:       {r:'open',     l:'open'},
    wh_shake:       {r:'open',     l:'open'},
    index_wag:      {r:'point',    l:'open'},
    index_circle:   {r:'point',    l:'open'},
    point_down:     {r:'point',    l:'open'},
    bent_knuckles:  {r:'bent',     l:'bent'},
    roll_forward:   {r:'bent',     l:'bent'},
    l_chin:         {r:'l_shape',  l:'open'},
    fingers_temple: {r:'five',     l:'open'},
    brush_forward:  {r:'five',     l:'open'},
    both_index_up:  {r:'point',    l:'point'},
    bring_together: {r:'point',    l:'point'},
    beckon_in:      {r:'curved',   l:'open'},
    point_away:     {r:'point',    l:'open'},
    push_forward:   {r:'flat',     l:'open'},
    curved_out:     {r:'curved',   l:'curved'},
    pull_toward:    {r:'curved',   l:'curved'},
    thumb_middle_chest:{r:'ok_sign',l:'open'},
    pull_out:       {r:'ok_sign',  l:'open'},
    cross_arms_chest:{r:'flat',    l:'flat'},
    hug_motion:     {r:'flat',     l:'flat'},
    index_temple:   {r:'point',    l:'open'},
    circle_small:   {r:'point',    l:'open'},
    flat_forehead:  {r:'flat',     l:'open'},
    drop_forward:   {r:'flat',     l:'open'},
    fist_temple:    {r:'fist',     l:'open'},
    flick_index:    {r:'point',    l:'open'},
    v_eyes:         {r:'v_shape',  l:'open'},
    cup_ear:        {r:'curved',   l:'open'},
    index_lips:     {r:'point',    l:'open'},
    fists_tap_wrist:{r:'fist',     l:'fist'},
    open_palm:      {r:'open',     l:'open'},
    wiggle_fingers: {r:'five',     l:'open'},
    wiggle:         {r:'open',     l:'open'},
    hand_cheek:     {r:'flat',     l:'open'},
    tilt_head:      {r:'flat',     l:'open'},
    two_fingers_walk:{r:'v_shape', l:'open'},
    chop_palm:      {r:'flat',     l:'open'},
    both_palms_out: {r:'open',     l:'open'},
    fingertips_tap: {r:'pinch',    l:'pinch'},
    both_open:      {r:'open',     l:'open'},
    flip_down:      {r:'open',     l:'open'},
    y_hands_down:   {r:'y_shape',  l:'y_shape'},
    now_sign:       {r:'y_shape',  l:'y_shape'},
    l_cheek:        {r:'l_shape',  l:'open'},
    tilt_forward:   {r:'l_shape',  l:'open'},
    thumb_cheek:    {r:'thumbs_up',l:'open'},
    roll_back:      {r:'thumbs_up',l:'open'},
    bent_arm_rise:  {r:'flat',     l:'open'},
    bent_hand_down: {r:'bent',     l:'open'},
    index_wrist_tap:{r:'point',    l:'open'},
    hands_apart:    {r:'open',     l:'open'},
    hands_close:    {r:'open',     l:'open'},
    quick_snap:     {r:'fist',     l:'open'},
    slow_drag:      {r:'flat',     l:'open'},
    claw_chin:      {r:'curved',   l:'open'},
    twist_drop:     {r:'curved',   l:'open'},
    shiver_fists:   {r:'fist',     l:'fist'},
    clap_once:      {r:'flat',     l:'flat'},
    h_arm_cross:    {r:'h_shape',  l:'h_shape'},
    o_sign:         {r:'ok_sign',  l:'open'},
    flat_surface:   {r:'flat',     l:'flat'},
    five_chin:      {r:'five',     l:'open'},
    five_forehead:  {r:'five',     l:'open'},
    l_forehead:     {r:'l_shape',  l:'open'},
    l_together:     {r:'l_shape',  l:'l_shape'},
    baby_rock:      {r:'fist',     l:'fist'},
    number_1:       {r:'point',    l:'open'},
    number_2:       {r:'v_shape',  l:'open'},
    number_3:       {r:'w_shape',  l:'open'},
  };
  if (frame && frame.startsWith('letter_')) {
    const ch = frame.slice(7);
    const lhs = {a:'fist',b:'flat',c:'curved',d:'point',e:'pinch',f:'f_shape',
                 g:'point',h:'h_shape',i:'pinky_up',j:'pinky_up',k:'point',
                 l:'l_shape',m:'fist',n:'fist',o:'ok_sign',p:'point',q:'point',
                 r:'crossed',s:'fist',t:'fist',u:'h_shape',v:'v_shape',w:'w_shape',
                 x:'hook',y:'y_shape',z:'point'};
    return { r: lhs[ch] || 'fist', l: 'open' };
  }
  if (frame && frame.startsWith('number_')) return {r:'point',l:'open'};
  return map[frame] || {r:'open',l:'open'};
};

// ─────────────────────────────────────────────────────────────────────────────
// Arm pose per frame: [Rx, Rz, Lx, Lz, Hy(head y-rot), Hx(head x-rot)]
// ─────────────────────────────────────────────────────────────────────────────
const POSE = {
  neutral:          [ 0.0,  0.0,  0.0,  0.0,  0.0,  0.0],
  wave_right:       [-2.3, -1.3,  0.0,  0.0,  0.0,  0.0],
  wave_left:        [ 0.0,  0.0, -2.3,  1.3,  0.0,  0.0],
  hand_to_chin:     [-2.8, -0.1,  0.0,  0.0,  0.0,  0.0],
  forward:          [-1.7,  0.0,  0.0,  0.0,  0.0,  0.0],
  fist_up:          [-3.0,  0.0, -3.0,  0.0,  0.0,  0.0],
  lift_up:          [-3.1,  0.0, -3.1,  0.0,  0.0,  0.0],
  shake:            [-2.2, -0.9, -2.2,  0.9,  0.0,  0.0],
  fist:             [-1.5, -0.1,  0.0,  0.0,  0.0,  0.0],
  nod_down:         [-1.3,  0.0,  0.0,  0.0,  0.0,  0.85],
  nod_up:           [-1.3,  0.0,  0.0,  0.0,  0.0, -0.55],
  hand_up:          [-2.9,  0.0,  0.0,  0.0,  0.0,  0.0],
  shake_left:       [-2.5, -1.5,  0.0,  0.0, -0.85, 0.0],
  shake_right:      [-2.5,  1.5,  0.0,  0.0,  0.85, 0.0],
  hand_to_chest:    [-1.1, -0.2,  0.0,  0.0,  0.0,  0.0],
  circle:           [-1.3, -1.1,  0.0,  0.0,  0.0,  0.0],
  fist_to_chest:    [-1.2,  0.0,  0.0,  0.0,  0.0,  0.0],
  circle_motion:    [-1.0,  1.0,  0.0,  0.0,  0.0,  0.0],
  thumbs_up:        [-1.5, -0.5,  0.4,  0.0,  0.0,  0.0],
  thumbs_down:      [ 1.1, -0.5,  0.0,  0.0,  0.0,  0.0],
  w_sign:           [-2.1, -0.7,  0.0,  0.0,  0.0,  0.0],
  to_mouth:         [-2.8,  0.0,  0.0,  0.0,  0.0,  0.0],
  fingers_together: [-2.6, -0.1,  0.0,  0.0,  0.0,  0.0],
  repeat:           [-2.6, -0.1, -1.1,  0.0,  0.0,  0.0],
  hands_together:   [-1.9, -1.1, -1.9,  1.1,  0.0,  0.0],
  roof_shape:       [-2.5, -1.5, -2.5,  1.5,  0.0,  0.0],
  f_sign:           [-1.9, -0.8,  0.0,  0.0,  0.0,  0.0],
  hook_index:       [-1.7, -0.3, -1.7,  0.3,  0.0,  0.0],
  twist:            [-1.6,  1.1, -1.6, -1.1,  0.0,  0.0],
  hands_up:         [-3.0,  0.0, -3.0,  0.0,  0.0,  0.0],
  chest_circle:     [-1.1,  0.75,-1.1, -0.75, 0.0,  0.0],
  hands_to_face:    [-2.9,  0.0, -2.9,  0.0,  0.0,  0.55],
  down_motion:      [-1.0,  0.0, -1.0,  0.0,  0.0,  0.95],
  point_forward:    [-1.9,  0.0,  0.0,  0.0,  0.0,  0.0],

  // pronouns
  point_self:       [-0.6, -0.1,  0.0,  0.0,  0.0,  0.0],  // point at own chest
  arc_right:        [-1.9,  0.8,  0.0,  0.0,  0.0,  0.0],
  point_right:      [-1.4,  0.7,  0.0,  0.0,  0.0,  0.0],
  sweep_arc:        [-1.5,  1.0,  0.0,  0.0,  0.0,  0.0],

  // name
  h_tap:            [-1.9, -0.2, -1.7,  0.2,  0.0,  0.0],
  h_tap2:           [-1.7, -0.2, -1.9,  0.2,  0.0,  0.0],

  // what/where/when/how/who/why
  palms_up:         [-0.7, -0.4, -0.7,  0.4,  0.0,  0.0],
  wh_shake:         [-0.7, -0.5, -0.7,  0.5,  0.0,  0.0],
  index_wag:        [-2.0,  0.2,  0.0,  0.0,  0.0,  0.0],
  index_circle:     [-1.8,  0.0,  0.0,  0.0,  0.0,  0.0],
  point_down:       [ 0.5, -0.1,  0.0,  0.0,  0.0,  0.0],
  bent_knuckles:    [-1.2, -0.3, -1.2,  0.3,  0.0,  0.0],
  roll_forward:     [-1.0,  0.0, -1.0,  0.0,  0.0,  0.0],
  l_chin:           [-2.4, -0.2,  0.0,  0.0,  0.0,  0.0],
  fingers_temple:   [-2.5, -0.4,  0.0,  0.0,  0.0,  0.0],
  brush_forward:    [-2.0,  0.0,  0.0,  0.0,  0.0,  0.0],

  // meet
  both_index_up:    [-2.8, -0.3, -2.8,  0.3,  0.0,  0.0],
  bring_together:   [-2.8, -0.1, -2.8,  0.1,  0.0,  0.0],

  // come / go
  beckon_in:        [-1.6,  0.0,  0.0,  0.0,  0.0,  0.0],
  point_away:       [-1.9,  0.0,  0.0,  0.0,  0.0,  0.0],
  push_forward:     [-1.5,  0.0,  0.0,  0.0,  0.0,  0.0],

  // want
  curved_out:       [-1.2, -0.5, -1.2,  0.5,  0.0,  0.0],
  pull_toward:      [-0.8, -0.3, -0.8,  0.3,  0.0,  0.0],

  // like / love
  thumb_middle_chest:[-0.9, -0.1, 0.0,  0.0,  0.0,  0.0],
  pull_out:         [-1.4, -0.1,  0.0,  0.0,  0.0,  0.0],
  cross_arms_chest: [-0.7, -0.5, -0.7,  0.5,  0.0,  0.0],
  hug_motion:       [-0.5, -0.7, -0.5,  0.7,  0.0,  0.0],

  // think / know / understand / see / hear / speak
  index_temple:     [-2.6, -0.3,  0.0,  0.0,  0.0,  0.0],
  circle_small:     [-2.4, -0.3,  0.0,  0.0,  0.0,  0.0],
  flat_forehead:    [-2.7,  0.0,  0.0,  0.0,  0.0,  0.0],
  drop_forward:     [-1.8,  0.0,  0.0,  0.0,  0.0,  0.0],
  fist_temple:      [-2.6, -0.2,  0.0,  0.0,  0.0,  0.0],
  flick_index:      [-2.4, -0.2,  0.0,  0.0,  0.0,  0.0],
  v_eyes:           [-2.5,  0.0,  0.0,  0.0,  0.0,  0.0],
  cup_ear:          [-2.4,  0.5,  0.0,  0.0,  0.0,  0.0],
  index_lips:       [-2.8,  0.0,  0.0,  0.0,  0.0,  0.0],

  // work / study / sleep / walk / stop / wait / more / finish
  fists_tap_wrist:  [-1.0, -0.2, -0.5,  0.2,  0.0,  0.0],
  open_palm:        [-1.5,  0.0,  0.0,  0.0,  0.0,  0.0],
  wiggle_fingers:   [-1.5, -0.2,  0.0,  0.0,  0.0,  0.0],
  wiggle:           [-0.7, -0.4, -0.7,  0.4,  0.0,  0.0],
  hand_cheek:       [-2.4,  0.5,  0.0,  0.0,  0.0,  0.0],
  tilt_head:        [-2.4,  0.5,  0.0,  0.0,  0.0,  0.55],
  two_fingers_walk: [-1.4,  0.0,  0.0,  0.0,  0.0,  0.0],
  chop_palm:        [-1.2, -0.3,  0.0,  0.0,  0.0,  0.0],
  both_palms_out:   [-0.8, -0.4, -0.8,  0.4,  0.0,  0.0],
  fingertips_tap:   [-1.3, -0.2, -1.3,  0.2,  0.0,  0.0],
  both_open:        [-1.0, -0.5, -1.0,  0.5,  0.0,  0.0],
  flip_down:        [ 0.2, -0.4,  0.2,  0.4,  0.0,  0.0],

  // time words
  y_hands_down:     [-0.6, -0.4, -0.6,  0.4,  0.0,  0.0],
  now_sign:         [-0.6, -0.3, -0.6,  0.3,  0.0,  0.0],
  l_cheek:          [-2.4,  0.5,  0.0,  0.0,  0.0,  0.0],
  tilt_forward:     [-2.0,  0.3,  0.0,  0.0,  0.0,  0.0],
  thumb_cheek:      [-2.4, -0.3,  0.0,  0.0,  0.0,  0.0],
  roll_back:        [-2.0, -0.5,  0.0,  0.0,  0.0,  0.0],
  bent_arm_rise:    [-2.2,  0.0,  0.0,  0.0,  0.0,  0.0],
  bent_hand_down:   [ 0.3,  0.0,  0.0,  0.0,  0.0,  0.0],
  index_wrist_tap:  [-1.4,  0.4,  0.0,  0.0,  0.0,  0.0],

  // descriptors
  hands_apart:      [-0.8, -0.8, -0.8,  0.8,  0.0,  0.0],
  hands_close:      [-0.8, -0.3, -0.8,  0.3,  0.0,  0.0],
  quick_snap:       [-2.2,  0.0,  0.0,  0.0,  0.0,  0.0],
  slow_drag:        [-1.2,  0.0,  0.0,  0.0,  0.0,  0.0],
  claw_chin:        [-2.3,  0.0,  0.0,  0.0,  0.0,  0.0],
  twist_drop:       [ 0.8,  0.0,  0.0,  0.0,  0.0,  0.0],
  shiver_fists:     [-0.6, -0.3, -0.6,  0.3,  0.0,  0.0],

  // places / family
  clap_once:        [-1.2, -0.5, -1.2,  0.5,  0.0,  0.0],
  h_arm_cross:      [-1.5, -0.4, -1.5,  0.4,  0.0,  0.0],
  o_sign:           [-1.5, -0.3,  0.0,  0.0,  0.0,  0.0],
  flat_surface:     [-1.2, -0.3, -1.2,  0.3,  0.0,  0.0],
  five_chin:        [-2.4,  0.0,  0.0,  0.0,  0.0,  0.0],
  five_forehead:    [-2.8,  0.0,  0.0,  0.0,  0.0,  0.0],
  l_forehead:       [-2.8, -0.3,  0.0,  0.0,  0.0,  0.0],
  l_together:       [-2.5, -0.3, -2.5,  0.3,  0.0,  0.0],
  baby_rock:        [-1.0, -0.3, -1.0,  0.3,  0.0,  0.0],

  // numbers
  number_1:         [-2.8,  0.0,  0.0,  0.0,  0.0,  0.0],
  number_2:         [-2.4, -0.4, -2.4,  0.4,  0.0,  0.0],
  number_3:         [-2.1, -0.6, -1.1,  0.3,  0.0,  0.0],
};

// Unique arm poses for 26 fingerspelling letters
const LETTER_POSE = {
  a:[-2.7,-0.1, 0.0, 0.0], b:[-2.4,-0.4, 0.0, 0.0], c:[-2.0,-1.0, 0.0, 0.0],
  d:[-1.6,-0.2, 0.0, 0.0], e:[-1.0,-0.1, 0.0, 0.0], f:[-1.2,-1.0, 0.0, 0.0],
  g:[-2.1, 0.6, 0.0, 0.0], h:[-1.7, 0.0, 0.0, 0.0], i:[-0.6,-0.3, 0.0, 0.0],
  j:[-2.8,-0.4, 0.0, 0.0], k:[-1.9,-0.5, 0.0, 0.0], l:[-0.8,-1.2, 0.0, 0.0],
  m:[-1.4, 0.0,-1.4,-0.5], n:[-1.2, 0.2,-0.8,-0.3], o:[-2.0,-0.7,-2.0, 0.7],
  p:[-0.5,-0.3, 0.0, 0.0], q:[-0.3,-0.7, 0.0, 0.0], r:[-1.5,-1.2, 0.0, 0.0],
  s:[-1.9, 0.9, 0.0, 0.0], t:[-2.5, 0.3, 0.0, 0.0], u:[-1.8,-0.8,-1.8, 0.8],
  v:[-2.4,-1.0,-2.4, 1.0], w:[-1.1,-0.9,-1.1, 0.9], x:[-1.4,-1.4,-1.4, 1.4],
  y:[-0.7,-1.4, 0.0, 0.0], z:[-0.4, 0.0,-2.5,-0.5],
};

// ─────────────────────────────────────────────────────────────────────────────
// Hand component with 5 articulated fingers
// ─────────────────────────────────────────────────────────────────────────────
function Hand({ side, handshape }) {
  const refs = {
    tbB:useRef(),tbM:useRef(), ixB:useRef(),ixM:useRef(),
    mdB:useRef(),mdM:useRef(), rgB:useRef(),rgM:useRef(),
    pkB:useRef(),pkM:useRef(),
  };

  useEffect(() => {
    const s = HS[handshape] || HS.open;
    const fl = side==='left' ? -1 : 1;
    const set = (bRef,mRef,bx,bz,mx) => {
      if(bRef.current){ bRef.current.rotation.x=bx; bRef.current.rotation.z=(bz||0)*fl; }
      if(mRef.current)  mRef.current.rotation.x=mx;
    };
    set(refs.tbB,refs.tbM,s.thumb[0],s.thumb[1],s.thumb[2]);
    set(refs.ixB,refs.ixM,s.index[0],0,s.index[1]);
    set(refs.mdB,refs.mdM,s.middle[0],0,s.middle[1]);
    set(refs.rgB,refs.rgM,s.ring[0],0,s.ring[1]);
    set(refs.pkB,refs.pkM,s.pinky[0],0,s.pinky[1]);
  }, [handshape, side]);

  const sk='#f5c5a3';
  const fl=side==='left'?-1:1;
  const fi=(bRef,mRef,x,y,bs,ms)=>(
    <group ref={bRef} position={[x,y,0]}>
      <mesh position={[0,-bs[1]/2,0]}>
        <cylinderGeometry args={[bs[0],bs[0]*0.88,bs[1],8]}/><meshStandardMaterial color={sk}/>
      </mesh>
      <group ref={mRef} position={[0,-bs[1],0]}>
        <mesh position={[0,-ms[1]/2,0]}>
          <cylinderGeometry args={[ms[0],ms[0]*0.88,ms[1],8]}/><meshStandardMaterial color={sk}/>
        </mesh>
        <mesh position={[0,-ms[1]-0.012,0]}>
          <sphereGeometry args={[ms[0],8,8]}/><meshStandardMaterial color={sk}/>
        </mesh>
      </group>
    </group>
  );
  const tx=0.066*fl,ix=0.038*fl,mx=0.013*fl,rx=-0.013*fl,px=-0.038*fl;
  return (
    <group>
      <mesh position={[0,-0.86,0]}>
        <boxGeometry args={[0.15,0.09,0.06]}/><meshStandardMaterial color={sk}/>
      </mesh>
      {fi(refs.tbB,refs.tbM,tx,-0.87,[0.026,0.09],[0.022,0.075])}
      {fi(refs.ixB,refs.ixM,ix,-0.94,[0.026,0.11],[0.022,0.085])}
      {fi(refs.mdB,refs.mdM,mx,-0.94,[0.026,0.115],[0.022,0.090])}
      {fi(refs.rgB,refs.rgM,rx,-0.94,[0.024,0.105],[0.020,0.082])}
      {fi(refs.pkB,refs.pkM,px,-0.94,[0.022,0.092],[0.018,0.070])}
    </group>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Avatar body + arms
// ─────────────────────────────────────────────────────────────────────────────
function Avatar({ currentFrame, rightHS, leftHS }) {
  const R=useRef(), L=useRef(), H=useRef();

  useEffect(()=>{
    if(!R.current||!L.current) return;
    R.current.rotation.set(0,0,0);
    L.current.rotation.set(0,0,0);
    if(H.current) H.current.rotation.set(0,0,0);

    let p = null;
    if(currentFrame && currentFrame.startsWith('letter_')){
      const ch=currentFrame.slice(7);
      p=LETTER_POSE[ch]||[-1.5,0,0,0];
    } else if(currentFrame && currentFrame.startsWith('number_')){
      const nMap={'0':[-2.2,-0.6,-2.2,0.6],'1':[-2.8,0,0,0],'2':[-2.5,-0.5,-2.5,0.5],
                  '3':[-2.1,-0.7,-1.1,0.3],'4':[-1.7,-0.8,-1.7,0.8],'5':[-1.9,-1.0,-1.9,1.0],
                  '6':[-1.3,-1.0,0,0],'7':[-0.8,-0.5,-1.9,0],'8':[-2.6,0.7,0,0],'9':[-0.5,-0.3,0,0]};
      p=nMap[currentFrame.slice(7)]||[-1.5,0,0,0];
    } else {
      const pose=POSE[currentFrame];
      if(pose){
        R.current.rotation.x=pose[0]; R.current.rotation.z=pose[1];
        L.current.rotation.x=pose[2]; L.current.rotation.z=pose[3];
        if(H.current){ H.current.rotation.y=pose[4]; H.current.rotation.x=pose[5]; }
      }
      return;
    }
    if(p){
      R.current.rotation.x=p[0]; R.current.rotation.z=p[1];
      if(p[2])L.current.rotation.x=p[2];
      if(p[3])L.current.rotation.z=p[3];
    }
  },[currentFrame]);

  const sk='#f5c5a3';
  const Arm=({pivRef,side,hs})=>(
    <group ref={pivRef} position={[side==='right'?0.44:-0.44,1.60,0]}>
      <mesh position={[0,-0.21,0]}><cylinderGeometry args={[0.09,0.08,0.42,10]}/><meshStandardMaterial color={sk}/></mesh>
      <mesh position={[0,-0.44,0]}><sphereGeometry args={[0.09,10,10]}/><meshStandardMaterial color={sk}/></mesh>
      <mesh position={[0,-0.64,0]}><cylinderGeometry args={[0.075,0.065,0.38,10]}/><meshStandardMaterial color={sk}/></mesh>
      <mesh position={[0,-0.84,0]}><sphereGeometry args={[0.065,10,10]}/><meshStandardMaterial color={sk}/></mesh>
      <Hand side={side} handshape={hs}/>
    </group>
  );

  return (
    <group position={[0,-0.55,0]}>
      <mesh ref={H} position={[0,2.05,0]}><sphereGeometry args={[0.32,32,32]}/><meshStandardMaterial color={sk}/></mesh>
      <mesh position={[0,1.77,0]}><cylinderGeometry args={[0.10,0.12,0.18,16]}/><meshStandardMaterial color={sk}/></mesh>
      <mesh position={[0,1.22,0]}><cylinderGeometry args={[0.30,0.28,0.90,32]}/><meshStandardMaterial color="#3b82f6"/></mesh>
      <mesh position={[0,0.72,0]}><cylinderGeometry args={[0.28,0.25,0.22,32]}/><meshStandardMaterial color="#1e40af"/></mesh>
      <mesh position={[-0.14,0.25,0]}><cylinderGeometry args={[0.11,0.09,0.72,16]}/><meshStandardMaterial color="#1e293b"/></mesh>
      <mesh position={[0.14,0.25,0]}><cylinderGeometry args={[0.11,0.09,0.72,16]}/><meshStandardMaterial color="#1e293b"/></mesh>
      <Arm pivRef={R} side="right" hs={rightHS}/>
      <Arm pivRef={L} side="left"  hs={leftHS}/>
    </group>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Sign guide
// ─────────────────────────────────────────────────────────────────────────────
const GUIDE = {
  hello:{emoji:'👋',desc:'Open hand, wave side to side near forehead',steps:['Raise open right hand to forehead height','Palm faces outward','Wave hand left–right 2–3 times']},
  thank_you:{emoji:'🙏',desc:'Flat hand from chin moves forward',steps:['Touch flat fingers to chin','Move hand forward toward person','End with palm facing up']},
  help:{emoji:'🆘',desc:'Fist on open palm; both hands rise upward',steps:['Make a fist (dominant hand)','Place on flat open other palm','Lift both hands upward together']},
  yes:{emoji:'✅',desc:'Closed fist nods up and down',steps:['Close hand to a fist','Bend wrist up and down','Repeat 2–3 times']},
  no:{emoji:'❌',desc:'Index + middle finger snap to thumb twice',steps:['Extend index and middle fingers','Snap closed to meet thumb','Repeat sharply twice']},
  please:{emoji:'🤲',desc:'Flat hand circles on chest',steps:['Place flat hand on chest','Small circular motion','Repeat twice']},
  sorry:{emoji:'😔',desc:'Closed fist circles over the heart',steps:['Make a fist','Hold over heart','Slow circular motion twice']},
  good:{emoji:'👍',desc:'Thumbs up — hand from chin moving forward',steps:['Touch fingers to chin','Move forward','End thumb up']},
  bad:{emoji:'👎',desc:'Thumbs down — hand drops from chin',steps:['Touch hand to chin','Rotate and drop downward','End thumb down']},
  water:{emoji:'💧',desc:'W-hand (3 fingers) taps chin twice',steps:['Extend index, middle, ring fingers','Keep thumb and pinky tucked','Tap to chin twice']},
  food:{emoji:'🍽️',desc:'Pinched fingertips tap mouth twice',steps:['Pinch all fingertips together','Bring to lips','Tap mouth twice']},
  home:{emoji:'🏠',desc:'Fingertips tap cheek, then flat hand at jaw',steps:['Pinched fingers to cheek','Move to jaw/chin','Open to flat hand']},
  family:{emoji:'👨‍👩‍👧',desc:'F-hands circle outward and meet',steps:['Both: index touches thumb (F)','Hands start together','Circle outward, meet again']},
  friend:{emoji:'🤝',desc:'Hook index fingers, swap positions',steps:['Hook right index over left','Swap: left over right','Swing both hands down']},
  happy:{emoji:'😊',desc:'Both hands brush upward on chest',steps:['Both flat hands on chest','Brush upward in circles','Repeat twice']},
  sad:{emoji:'😢',desc:'Both hands draw slowly down face',steps:['Open hands at eye level','Draw slowly down face','Drop head slightly']},
  you:{emoji:'👉',desc:'Index finger points at the other person',steps:['Extend index finger','Point directly at person','Brief direct point']},
  me:{emoji:'🫵',desc:'Index finger points at own chest',steps:['Extend index finger','Point at your own chest','Brief inward point']},
  i:{emoji:'🫵',desc:'Index finger points at own chest',steps:['Extend index finger','Point at your own chest']},
  we:{emoji:'🤲',desc:'Point to self, then arc to include group',steps:['Point at own chest','Arc arm to sweep right','Indicates "us/we"']},
  he:{emoji:'👉',desc:'Point to the person being referred to',steps:['Extend index finger','Point toward the person (or side space)']},
  she:{emoji:'👉',desc:'Point to the person being referred to',steps:['Extend index finger','Point toward the person (or side space)']},
  they:{emoji:'👋',desc:'Point out, then sweep to arc',steps:['Point index to the side','Sweep in an arc','Indicates multiple people']},
  name:{emoji:'📛',desc:'H-fingers tap each other twice',steps:['Both hands: extend index and middle (H-shape)','Place dominant H on top of other H','Tap twice']},
  what:{emoji:'🤷',desc:'Both palms up, shake slightly',steps:['Hold both hands out, palms up','Shake hands gently side to side','Lower eyebrows slightly']},
  where:{emoji:'📍',desc:'Index finger wags side to side',steps:['Extend index finger','Wag side to side','Brows raised in question']},
  when:{emoji:'🕐',desc:'Index circles then points down (like clock)',steps:['Index finger circles other index','Then points downward']},
  how:{emoji:'🤔',desc:'Bent hands, knuckles together, roll forward',steps:['Both hands bent at knuckles','Knuckles touch together','Roll forward revealing palms']},
  who:{emoji:'🔍',desc:'L-shape near chin, slight shake',steps:['Make L shape near chin','Shake slightly']},
  why:{emoji:'❓',desc:'Fingers at temple, brush forward',steps:['Open hand near temple','Brush fingers forward']},
  meet:{emoji:'🤝',desc:'Both index fingers rise and meet together',steps:['Both hands: index finger pointing up','Bring both index fingers together to meet in middle']},
  come:{emoji:'👋',desc:'Beckoning gesture — curl finger toward self',steps:['Extend index finger pointing away','Curl finger back toward yourself','Repeat once']},
  go:{emoji:'➡️',desc:'Point away and push forward',steps:['Extend index finger','Point in direction of going','Push hand forward']},
  want:{emoji:'🙌',desc:'Curved hands pull toward body',steps:['Both hands curved, palms up','Pull hands toward body','Like pulling something to you']},
  like:{emoji:'❤️',desc:'Thumb and middle finger from chest, pull out',steps:['Touch thumb and middle finger to chest','Pull hand away, fingers pinch together']},
  love:{emoji:'🤗',desc:'Cross arms over chest (hug yourself)',steps:['Cross both arms over chest','Hug yourself','Hold for a moment']},
  think:{emoji:'🤔',desc:'Index finger circles near temple',steps:['Extend index finger','Circle near temple 2 times']},
  know:{emoji:'💡',desc:'Flat hand to forehead, then drop forward',steps:['Touch flat hand to forehead','Move hand forward and down']},
  understand:{emoji:'👆',desc:'Fist at temple, flick index finger up',steps:['Closed fist near temple','Flick index finger upward sharply']},
  see:{emoji:'👁️',desc:'V-shape from eyes pointing forward',steps:['V-shape (index + middle) near eyes','Point V forward (what you are looking at)']},
  hear:{emoji:'👂',desc:'Cup hand behind ear',steps:['Curve hand','Hold behind ear','Tilt head slightly toward hand']},
  speak:{emoji:'🗣️',desc:'Index finger circles near mouth',steps:['Point index near lips','Small circular motion']},
  work:{emoji:'💼',desc:'Both fists tap wrist repeatedly',steps:['Both hands in fists','Tap dominant wrist on top of other','Repeat twice']},
  study:{emoji:'📚',desc:'Open palm, wiggle fingers (reading/writing)',steps:['Hold open palm flat','Wiggle fingers like reading']},
  sleep:{emoji:'😴',desc:'Flat hand on cheek, tilt head',steps:['Place flat hand on cheek','Tilt head toward hand','Eyes closed expression']},
  walk:{emoji:'🚶',desc:'Two fingers "walk" alternately',steps:['Extend index and middle (V-shape)','Alternate forward like legs walking']},
  stop:{emoji:'🛑',desc:'Chop flat hand onto open palm',steps:['Hold one hand flat, palm up','Chop other flat hand down onto it']},
  wait:{emoji:'⏳',desc:'Both palms out, wiggle fingers',steps:['Both hands out, palms forward','Wiggle fingers','Hold momentarily']},
  more:{emoji:'➕',desc:'Fingertips of both hands tap together',steps:['Pinch both hands fingertips together','Tap fingertips of one into other','Repeat']},
  finish:{emoji:'✅',desc:'Both open hands flip outward/down',steps:['Both hands open, palms facing self','Flip hands outward (palms now facing out)','Like "done/all gone"']},
  now:{emoji:'⬇️',desc:'Y-hands drop downward together',steps:['Both hands in Y-shape (thumb + pinky)','Drop hands downward together']},
  later:{emoji:'⏩',desc:'L-shape at cheek, tilt forward',steps:['Make L-shape (index up, thumb out)','Touch thumb to cheek','Tilt hand forward']},
  today:{emoji:'📅',desc:'Now sign — Y-hands drop down',steps:['Y-hands drop down (like NOW)']},
  tomorrow:{emoji:'📅',desc:'Thumb on cheek, roll forward',steps:['Thumbs-up touch cheek','Roll hand forward away from face']},
  yesterday:{emoji:'📅',desc:'Thumb on cheek, roll backward',steps:['Thumbs-up touch cheek','Roll hand backward (toward ear)']},
  morning:{emoji:'🌅',desc:'Bent arm rises like sun',steps:['Forearm horizontal at waist','Rise upward like sun rising']},
  night:{emoji:'🌙',desc:'Bent hand drops downward',steps:['Dominant bent hand','Drop over non-dominant arm like sun setting']},
  time:{emoji:'⏰',desc:'Index taps wrist (like watch)',steps:['Point index at wrist','Tap twice (like checking watch)']},
  big:{emoji:'🔲',desc:'Both hands move apart',steps:['Both hands horizontal, near each other','Move apart to show size']},
  small:{emoji:'🔹',desc:'Both hands move close together',steps:['Both hands apart','Bring close together']},
  fast:{emoji:'⚡',desc:'Quick snap of fingers/fist',steps:['Dominant fist','Quick forward flick']},
  slow:{emoji:'🐢',desc:'Slow drag of hand over other arm',steps:['Slide dominant hand slowly up non-dominant arm']},
  hot:{emoji:'🔥',desc:'Claw hand at chin, twist away',steps:['Claw hand near chin','Twist and drop hand away']},
  cold:{emoji:'❄️',desc:'Both fists shiver near shoulders',steps:['Both hands in fists','Shake/shiver near shoulders']},
  school:{emoji:'🏫',desc:'Clap hands once',steps:['Open hands','Clap once']},
  hospital:{emoji:'🏥',desc:'H-fingers trace cross on upper arm',steps:['H-shape (index+middle)','Trace cross on upper arm']},
  office:{emoji:'🏢',desc:'O-sign, then flat surface below it',steps:['O-shape with hand','Move over flat other hand (desk)']},
  mother:{emoji:'👩',desc:'5-hand (open) taps chin',steps:['Open five hand','Tap thumb to chin twice']},
  father:{emoji:'👨',desc:'5-hand (open) taps forehead',steps:['Open five hand','Tap thumb to forehead twice']},
  brother:{emoji:'👦',desc:'L at forehead, then L hands come together',steps:['L at forehead','Bring down and join two L-shapes']},
  sister:{emoji:'👧',desc:'L at chin, then L hands come together',steps:['L at chin (like GIRL)','Bring down and join two L-shapes']},
  son:{emoji:'👶',desc:'Baby rocking + point right',steps:['Rock arms like holding baby','Point to the right (male space)']},
  daughter:{emoji:'👶',desc:'Baby rocking + point right',steps:['Rock arms like holding baby','Point to the side']},
};

function SignGuideCard({ word, gestureId, category, frameIdx, totalFrames }) {
  if (!word) return null;
  const isSpell = category==='fingerspelling';
  const guide   = GUIDE[gestureId];
  return (
    <div style={{
      background:'white',borderRadius:14,padding:'14px 16px',marginTop:10,
      boxShadow:'0 4px 20px rgba(0,0,0,0.09)',
      border:`2px solid ${isSpell?'#ede9fe':'#e0f2fe'}`,transition:'all 0.3s',
    }}>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'flex-start',marginBottom:8}}>
        <div style={{display:'flex',gap:10,alignItems:'center'}}>
          <span style={{fontSize:'1.9rem'}}>{guide?.emoji||(isSpell?'✋':'🤝')}</span>
          <div>
            <div style={{fontFamily:'Manrope,sans-serif',fontWeight:800,fontSize:'1.05rem',color:'#1e293b'}}>
              {word.toUpperCase()}
            </div>
            <div style={{display:'inline-block',fontSize:'0.68rem',fontWeight:700,padding:'2px 8px',borderRadius:20,marginTop:2,
              background:isSpell?'#ede9fe':'#e0f2fe',color:isSpell?'#7c3aed':'#0284c7'}}>
              {isSpell?'FINGERSPELLED':(gestureId||'').replace(/_/g,' ').toUpperCase()||'ISL SIGN'}
            </div>
          </div>
        </div>
        {totalFrames>1&&(
          <div style={{display:'flex',gap:4,paddingTop:4}}>
            {Array.from({length:totalFrames}).map((_,i)=>(
              <div key={i} style={{width:7,height:7,borderRadius:'50%',
                background:i===frameIdx?'#0ea5e9':'#e2e8f0',transition:'background 0.2s'}}/>
            ))}
          </div>
        )}
      </div>
      {guide&&<p style={{fontSize:'0.85rem',color:'#475569',margin:'0 0 8px',lineHeight:1.5}}>{guide.desc}</p>}
      {isSpell&&<p style={{fontSize:'0.85rem',color:'#6d28d9',margin:'0 0 8px',lineHeight:1.5}}>
        {word.length===1?`Fingerspell letter "${word.toUpperCase()}"`:
          `Spelling: ${word.toUpperCase().split('').join(' · ')}`}
      </p>}
      {guide?.steps&&(
        <div style={{display:'flex',flexDirection:'column',gap:4}}>
          {guide.steps.map((step,i)=>(
            <div key={i} style={{display:'flex',gap:8,alignItems:'flex-start'}}>
              <div style={{minWidth:18,height:18,borderRadius:'50%',flexShrink:0,
                background:'linear-gradient(135deg,#0284c7,#0ea5e9)',
                color:'white',fontSize:'0.65rem',fontWeight:700,
                display:'flex',alignItems:'center',justifyContent:'center',marginTop:2}}>{i+1}</div>
              <p style={{margin:0,fontSize:'0.80rem',color:'#374151',lineHeight:1.5}}>{step}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function ProgressStrip({ animations, current }) {
  if(!animations||animations.length<2) return null;
  return (
    <div style={{display:'flex',flexWrap:'wrap',gap:5,marginBottom:8}}>
      {animations.map((a,i)=>(
        <div key={i} style={{padding:'3px 10px',borderRadius:20,fontSize:'0.77rem',fontWeight:700,
          fontFamily:'Manrope,sans-serif',transition:'all 0.3s',
          background:i===current?'#0ea5e9':(i<current?'#bae6fd':'#f1f5f9'),
          color:i===current?'white':(i<current?'#0369a1':'#94a3b8'),
          border:i===current?'2px solid #0284c7':'2px solid transparent'}}>
          {a.word.toUpperCase()}
        </div>
      ))}
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// Main export
// ─────────────────────────────────────────────────────────────────────────────
function ISLAvatar({ animationData, isPlaying, onAnimationComplete }) {
  const [frame,   setFrame]   = useState('neutral');
  const [rHS,     setRHS]     = useState('open');
  const [lHS,     setLHS]     = useState('open');
  const [word,    setWord]    = useState('');
  const [gid,     setGid]     = useState('');
  const [cat,     setCat]     = useState('');
  const [aIdx,    setAIdx]    = useState(0);
  const [fIdx,    setFIdx]    = useState(0);
  const [totF,    setTotF]    = useState(0);

  useEffect(()=>{
    if(!animationData||!isPlaying) return;
    const anims=animationData.animations;
    let i=0,j=0;
    const tick=setInterval(()=>{
      if(i>=anims.length){
        clearInterval(tick);
        setFrame('neutral');setRHS('open');setLHS('open');
        setWord('');setGid('');setCat('');
        if(onAnimationComplete) onAnimationComplete();
        return;
      }
      const anim=anims[i];
      setWord(anim.word);setGid(anim.gesture_id);setCat(anim.category);
      setAIdx(i);setTotF(anim.frames.length);setFIdx(j);
      const cur=j<anim.frames.length?anim.frames[j]:'neutral';
      const hs=FHS(cur);
      setFrame(cur);setRHS(hs.r);setLHS(hs.l);
      j<anim.frames.length?j++:(i++,j=0);
    },750);
    return ()=>clearInterval(tick);
  },[animationData,isPlaying]);

  if(!animationData) return (
    <div style={{width:'100%',borderRadius:16,overflow:'hidden',background:'linear-gradient(160deg,#e0f2fe,#f0fdf4)'}}>
      <div style={{height:330,display:'flex',flexDirection:'column',alignItems:'center',justifyContent:'center',gap:14}}>
        <div style={{fontSize:'3.5rem'}}>🤝</div>
        <p style={{fontWeight:600,fontSize:'1rem',margin:0,color:'#64748b'}}>
          Enter text and click <strong>Translate to ISL</strong>
        </p>
        <p style={{fontSize:'0.82rem',color:'#94a3b8',margin:0,maxWidth:270,textAlign:'center'}}>
          60+ signs supported · English & Hindi · Step-by-step guide
        </p>
      </div>
    </div>
  );

  return (
    <div style={{width:'100%'}}>
      <ProgressStrip animations={animationData.animations} current={aIdx}/>
      <div style={{width:'100%',height:330,borderRadius:14,overflow:'hidden',position:'relative',
        background:'linear-gradient(160deg,#dbeafe,#f0fdf4)',border:'1px solid rgba(14,165,233,0.15)'}}>
        <Canvas camera={{position:[0,1.05,3.9],fov:48}} style={{width:'100%',height:'100%'}}>
          <ambientLight intensity={0.9}/>
          <directionalLight position={[3,5,5]}   intensity={1.1}/>
          <directionalLight position={[-3,3,-3]} intensity={0.4}/>
          <pointLight       position={[0,3,2]}   intensity={0.5}/>
          <Avatar currentFrame={frame} rightHS={rHS} leftHS={lHS}/>
          <OrbitControls enableZoom={false} enablePan={false}
            minPolarAngle={Math.PI/4} maxPolarAngle={Math.PI/1.7} target={[0,0.5,0]}/>
        </Canvas>
        {word&&(
          <div style={{position:'absolute',top:10,left:'50%',transform:'translateX(-50%)',
            background:'rgba(255,255,255,0.94)',backdropFilter:'blur(8px)',
            padding:'5px 18px',borderRadius:22,fontFamily:'Manrope,sans-serif',
            fontWeight:800,fontSize:'0.95rem',color:'#0284c7',
            boxShadow:'0 2px 10px rgba(0,0,0,0.10)',pointerEvents:'none',whiteSpace:'nowrap'}}>
            {word.toUpperCase()}
          </div>
        )}
      </div>
      <SignGuideCard word={word} gestureId={gid} category={cat} frameIdx={fIdx} totalFrames={totF}/>
    </div>
  );
}

export default ISLAvatar;