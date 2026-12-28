/** Explicit raw wire schema, separate semantic conversion; no dispatch. */
import {zodResponseFormat,zodTextFormat,zodFunction,zodResponsesFunction} from "openai/helpers/zod";

export function wireDomain({name,wire,domain}) {
    if(typeof name!=="string" || !name || typeof wire?.parse!=="function" || typeof domain?.parse!=="function")
        throw new TypeError("explicit wire and domain schemas required");
    const helpers={
        response:zodResponseFormat(wire,name),
        text:zodTextFormat(wire,name),
        function:zodFunction({name,parameters:wire}),
        responses_function:zodResponsesFunction({name,parameters:wire})
    };
    const schemas={
        response:helpers.response.json_schema.schema,
        text:helpers.text.schema,
        function:helpers.function.function.parameters,
        responses_function:helpers.responses_function.parameters
    };
    // Callers must supply a nontransforming wire schema; this function does
    // not infer that property or repair a broad/incorrect wire contract.
    function convertParsed(value) {
        return domain.parse(wire.parse(value));
    }
    function decode(helper,raw) {
        if(!Object.hasOwn(helpers,helper)) throw new TypeError("unknown helper");
        let input;
        try {input=helpers[helper].$parseRaw(raw);}
        catch(error){return {accepted:false,stage:"wire",error:error.constructor.name};}
        try {return {accepted:true,stage:"domain",value:convertParsed(input)};}
        catch(error){return {accepted:false,stage:"domain",error:error.constructor.name};}
    }
    return {helpers,schemas,convertParsed,decode};
}
