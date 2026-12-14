// Generated from data/species.csv and data/eats.csv
MATCH (n) DETACH DELETE n;
CREATE (:Species {name:'wolf', diet:'carnivore', habitat:'riverbank', scientific:'Canis lupus'});
CREATE (:Species {name:'cougar', diet:'carnivore', habitat:'forest_edge', scientific:'Puma concolor'});
CREATE (:Species {name:'coyote', diet:'carnivore', habitat:'grassland', scientific:'Canis latrans'});
CREATE (:Species {name:'eagle', diet:'carnivore', habitat:'grassland', scientific:'Aquila chrysaetos'});
CREATE (:Species {name:'red_fox', diet:'carnivore', habitat:'grassland', scientific:'Vulpes vulpes'});
CREATE (:Species {name:'elk', diet:'herbivore', habitat:'riverbank', scientific:'Cervus canadensis'});
CREATE (:Species {name:'bison', diet:'herbivore', habitat:'grassland', scientific:'Bison bison'});
CREATE (:Species {name:'mule_deer', diet:'herbivore', habitat:'shrubsteppe', scientific:'Odocoileus hemionus'});
CREATE (:Species {name:'pronghorn', diet:'herbivore', habitat:'shrubsteppe', scientific:'Antilocapra americana'});
CREATE (:Species {name:'beaver', diet:'herbivore', habitat:'riverbank', scientific:'Castor canadensis'});
CREATE (:Species {name:'vole', diet:'herbivore', habitat:'grassland', scientific:'Microtus spp.'});
CREATE (:Species {name:'willow', diet:'producer', habitat:'', scientific:'Salix spp.'});
CREATE (:Species {name:'aspen', diet:'producer', habitat:'', scientific:'Populus tremuloides'});
CREATE (:Species {name:'grass', diet:'producer', habitat:'', scientific:'Poaceae'});
CREATE (:Species {name:'sagebrush', diet:'producer', habitat:'', scientific:'Artemisia tridentata'});
MATCH (a:Species {name:'wolf'}), (b:Species {name:'elk'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'wolf'}), (b:Species {name:'bison'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'wolf'}), (b:Species {name:'mule_deer'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'wolf'}), (b:Species {name:'pronghorn'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'wolf'}), (b:Species {name:'beaver'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'wolf'}), (b:Species {name:'coyote'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'cougar'}), (b:Species {name:'elk'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'cougar'}), (b:Species {name:'mule_deer'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'cougar'}), (b:Species {name:'pronghorn'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'cougar'}), (b:Species {name:'coyote'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'cougar'}), (b:Species {name:'red_fox'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'coyote'}), (b:Species {name:'vole'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'coyote'}), (b:Species {name:'pronghorn'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'eagle'}), (b:Species {name:'vole'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'eagle'}), (b:Species {name:'pronghorn'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'red_fox'}), (b:Species {name:'vole'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'elk'}), (b:Species {name:'willow'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'elk'}), (b:Species {name:'aspen'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'elk'}), (b:Species {name:'grass'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'bison'}), (b:Species {name:'grass'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'mule_deer'}), (b:Species {name:'sagebrush'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'mule_deer'}), (b:Species {name:'willow'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'pronghorn'}), (b:Species {name:'sagebrush'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'pronghorn'}), (b:Species {name:'grass'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'beaver'}), (b:Species {name:'willow'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'beaver'}), (b:Species {name:'aspen'}) CREATE (a)-[:EATS]->(b);
MATCH (a:Species {name:'vole'}), (b:Species {name:'grass'}) CREATE (a)-[:EATS]->(b);

// Species with a single predator
MATCH (p:Species)-[:EATS]->(h:Species {diet:'herbivore'})
WHERE NOT EXISTS { MATCH (q:Species)-[:EATS]->(h) WHERE q <> p }
RETURN p.name AS predator, h.name AS herbivore;

// What the wolf depends on
MATCH (:Species {name:'wolf'})-[:EATS*]->(x:Species {diet:'producer'})
RETURN DISTINCT x.name;

// Plants exposed if the wolf disappears
MATCH (h:Species {diet:'herbivore'})
WHERE NOT EXISTS { MATCH (q:Species)-[:EATS]->(h) WHERE q.name <> 'wolf' }
MATCH (h)-[:EATS]->(p:Species {diet:'producer'})
RETURN DISTINCT p.name;
