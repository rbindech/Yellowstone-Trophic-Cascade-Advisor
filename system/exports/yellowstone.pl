% Generated from data/species.csv and data/eats.csv
:- discontiguous eats/2.

carnivore(cougar).
carnivore(coyote).
carnivore(eagle).
carnivore(red_fox).
carnivore(wolf).
herbivore(beaver).
herbivore(bison).
herbivore(elk).
herbivore(mule_deer).
herbivore(pronghorn).
herbivore(vole).
producer(aspen).
producer(grass).
producer(sagebrush).
producer(willow).
lives_in(wolf, riverbank).
lives_in(cougar, forest_edge).
lives_in(coyote, grassland).
lives_in(eagle, grassland).
lives_in(red_fox, grassland).
lives_in(elk, riverbank).
lives_in(bison, grassland).
lives_in(mule_deer, shrubsteppe).
lives_in(pronghorn, shrubsteppe).
lives_in(beaver, riverbank).
lives_in(vole, grassland).
eats(wolf, elk).
eats(wolf, bison).
eats(wolf, mule_deer).
eats(wolf, pronghorn).
eats(wolf, beaver).
eats(wolf, coyote).
eats(cougar, elk).
eats(cougar, mule_deer).
eats(cougar, pronghorn).
eats(cougar, coyote).
eats(cougar, red_fox).
eats(coyote, vole).
eats(coyote, pronghorn).
eats(eagle, vole).
eats(eagle, pronghorn).
eats(red_fox, vole).
eats(elk, willow).
eats(elk, aspen).
eats(elk, grass).
eats(bison, grass).
eats(mule_deer, sagebrush).
eats(mule_deer, willow).
eats(pronghorn, sagebrush).
eats(pronghorn, grass).
eats(beaver, willow).
eats(beaver, aspen).
eats(vole, grass).

animal(X) :- carnivore(X).
animal(X) :- herbivore(X).
eaten(X) :- eats(_, X).
eatsIndirectly(X, Y) :- eats(X, Y).
eatsIndirectly(X, Z) :- eats(X, Y), eatsIndirectly(Y, Z).
competes(X, Y) :- eats(X, Z), eats(Y, Z), X \== Y.
otherPredator(H, P) :- eats(P, H), eats(Q, H), P \== Q.
reachesPlant(X) :- eatsIndirectly(X, P), producer(P).
apex(X) :- carnivore(X), \+ eaten(X).
uncontrolled(H) :- herbivore(H), \+ eaten(H).
soleControl(P, H) :- herbivore(H), eats(P, H), \+ otherPredator(H, P).
cutOff(X) :- animal(X), \+ reachesPlant(X).
exposed(P) :- uncontrolled(H), eats(H, P), producer(P).
violation(carnivore_eats_only_animals, X, Y) :- carnivore(X), eats(X, Y), producer(Y).
violation(herbivore_eats_only_plants, X, Y) :- herbivore(X), eats(X, Y), animal(Y).
violation(producer_eats_nothing, X, Y) :- producer(X), eats(X, Y).

% Try:  ?- apex(X).   ?- eatsIndirectly(wolf, Z).   ?- soleControl(P, H).
%       Remove the wolf: retractall(eats(wolf, _)), retract(carnivore(wolf)), then ?- exposed(P).
