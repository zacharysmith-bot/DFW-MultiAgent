/* Compatibility wrapper. The practice signals now live in Rubric Packs.
   score(key, answer, second) keeps the previous checker contract for tests. */
(function (root) {
  'use strict';
  var engine;
  var packs = null;
  if (typeof module === 'object' && module.exports) {
    engine = require('./rubric_engine.js');
    packs = {
      problem: require('./data/rubric_packs/problem-framing.json'),
      communication: require('./data/rubric_packs/readme-communication.json'),
      ai_use: require('./data/rubric_packs/ai-use-verification.json')
    };
  } else {
    engine = root.RubricEngine;
  }

  function score(key, answer, second) {
    if (!engine) throw new Error('Rubric engine is not loaded');
    if (!packs || !packs[key]) throw new Error('Rubric pack for ' + key + ' is not loaded');
    return engine.legacyScore(packs[key], answer, second);
  }

  function setPacks(map) { packs = map; }

  var api = {score: score, setPacks: setPacks};
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.PracticeCheck = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
