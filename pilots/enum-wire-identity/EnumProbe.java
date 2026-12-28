import com.fasterxml.jackson.annotation.*;
import com.fasterxml.jackson.databind.*;
import com.github.victools.jsonschema.generator.*;
import com.github.victools.jsonschema.module.jackson.*;
import java.lang.reflect.*;
import java.util.*;
import java.nio.file.*;
import java.security.MessageDigest;

public class EnumProbe {
 enum Plain {LOW,HIGH}
 enum Renamed {@JsonProperty("low") LOW,@JsonProperty("high") HIGH}
 enum Value {CELSIUS("celsius"),FAHRENHEIT("fahrenheit");private final String wire;Value(String wire){this.wire=wire;} @JsonValue public String wire(){return wire;}}
 enum FieldValue {CELSIUS("celsius"),FAHRENHEIT("fahrenheit");@JsonValue private final String wire;FieldValue(String wire){this.wire=wire;}}
 enum FieldNumber {READY(10),BLOCKED(20);@JsonValue private final int wire;FieldNumber(int wire){this.wire=wire;}}
 enum NumberValue {READY(10),BLOCKED(20);private final int wire;NumberValue(int wire){this.wire=wire;} @JsonValue public int wire(){return wire;}}
 enum Duplicate {LEFT("same"),RIGHT("same");private final String wire;Duplicate(String wire){this.wire=wire;} @JsonValue public String wire(){return wire;}}
 enum Alias {@JsonProperty("low") @JsonAlias("small") LOW,@JsonProperty("high") HIGH}
 public static class PlainBox {public Plain value;}
 public static class RenamedBox {public Renamed value;}
 public static class ValueBox {public Value value;}
 public static class FieldValueBox {public FieldValue value;}
 public static class FieldNumberBox {public FieldNumber value;}
 public static class NumberBox {public NumberValue value;}
 public static class DuplicateBox {public Duplicate value;}
 public static class AliasBox {public Alias value;}
 record T(String name,Class<?> box,Class<? extends Enum> kind){}
 static JsonNode candidate(Class<?> box){
  var config=new SchemaGeneratorConfigBuilder(SchemaVersion.DRAFT_2020_12,OptionPreset.PLAIN_JSON)
     .with(Option.FORBIDDEN_ADDITIONAL_PROPERTIES_BY_DEFAULT)
     .with(new JacksonModule(JacksonOption.FLATTENED_ENUMS_FROM_JSONVALUE,JacksonOption.FLATTENED_ENUMS_FROM_JSONPROPERTY));
  config.forFields().withRequiredCheck(f->true);
  return new SchemaGenerator(config.build()).generateSchema(box);
 }
 public static void main(String[] args)throws Exception{
  Class<?> k=Class.forName("com.openai.core.StructuredOutputsKt");
  String hash=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(Path.of(k.getProtectionDomain().getCodeSource().getLocation().toURI()))));
  if(!hash.equals("aa2d2dd3d653553f4426b188ba13519e4c76b7b1f0e3374a591a3ce5a2363e00"))throw new IllegalStateException("SDK jar pin");
  Method schema=k.getDeclaredMethod("extractSchema",Class.class), parse=k.getDeclaredMethod("strictResponseTypeFromJson",String.class,Class.class),serialize=k.getDeclaredMethod("toJsonString",Object.class);
  ObjectMapper mapper=new ObjectMapper();List<Map<String,Object>> results=new ArrayList<>();
  for(T t:List.of(new T("plain",PlainBox.class,Plain.class),new T("json_property",RenamedBox.class,Renamed.class),new T("json_value",ValueBox.class,Value.class),new T("json_value_field",FieldValueBox.class,FieldValue.class),new T("numeric_json_value_field",FieldNumberBox.class,FieldNumber.class),new T("numeric_json_value",NumberBox.class,NumberValue.class),new T("duplicate_json_value",DuplicateBox.class,Duplicate.class),new T("json_alias",AliasBox.class,Alias.class))){
   JsonNode baseline=((JsonNode)schema.invoke(null,t.box())).get("properties").get("value");
   JsonNode cand=candidate(t.box()).get("properties").get("value");
   List<Map<String,Object>> mappings=new ArrayList<>();Set<JsonNode> tokens=new LinkedHashSet<>();
   for(Object constant:t.kind().getEnumConstants()){
    Object box=t.box().getDeclaredConstructor().newInstance();t.box().getField("value").set(box,constant);
    JsonNode token=mapper.readTree((String)serialize.invoke(null,box)).get("value");
    mappings.add(Map.of("symbol",((Enum<?>)constant).name(),"wire",token));tokens.add(token);
   }
   for(JsonNode e:baseline.path("enum"))tokens.add(e);
   for(JsonNode e:cand.path("enum"))tokens.add(e);
   if(t.name().equals("json_alias"))tokens.add(mapper.getNodeFactory().textNode("small"));
   if(t.name().equals("numeric_json_value"))tokens.add(mapper.getNodeFactory().numberNode(0));
   List<Map<String,Object>> parsed=new ArrayList<>();
   for(JsonNode token:tokens){
    Map<String,Object> row=new LinkedHashMap<>();row.put("wire",token);
    try{
      Object x=parse.invoke(null,"{\"value\":"+token+"}",t.box());
      row.put("symbol",((Enum<?>)t.box().getField("value").get(x)).name());
    }catch(InvocationTargetException e){row.put("symbol",null);}
    parsed.add(row);
   }
   results.add(Map.of("case",t.name(),"baseline_schema",baseline,"option_schema",cand,"canonical",mappings,"parsed",parsed));
  }
  System.out.println(mapper.writeValueAsString(Map.of("sdk","5.12.0","jar_sha256",hash,"model_called",false,"cases",results)));
 }
}
