within FlattenCases;
block AttrOnly "Extends with an attribute-only modification"
  extends FlattenCases.ArrayMods(eacGai(each k(min=0)), eleGai(each k(min=0)));
end AttrOnly;
