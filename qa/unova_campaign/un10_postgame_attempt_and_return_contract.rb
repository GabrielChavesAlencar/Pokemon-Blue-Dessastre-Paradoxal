# State model only: no installation, no native battle result minted here.
module BlueUnovaPostgameReturnContract
  MEMBERS=%w[SHAUNTAL GRIMSLEY CAITLIN MARSHAL].freeze
  LEGENDS=%w[RESHIRAM ZEKROM].freeze
  ANCHOR=[4040,54,10].freeze
  CREDITS="N_CASTLE_NATIVE_CREDITS_ENDED".freeze
  ACTIVE="unova_postgame_active_attempt".freeze
  SEALED="unova_postgame_alder_receipt".freeze
  CLAIM="unova_second_dragon_receipt".freeze

  def self.first_valid?(state,first,adventure,native_contains)
    state.is_a?(Hash) && state["current"]=="UNOVA" && adventure.is_a?(String) && !adventure.empty? &&
      native_contains==true && first.is_a?(Hash) && LEGENDS.include?(first["species"]) &&
      first["personal_id"].is_a?(Integer) && first["adventure"]==adventure && first["anchor"]==ANCHOR &&
      state.fetch("field_events",{}).fetch("UNOVA",[]).include?(CREDITS)
  end

  def self.open(state,first,adventure,attempt,native_contains)
    return false unless first_valid?(state,first,adventure,native_contains) && attempt.is_a?(String) &&
      !attempt.empty? && !state.key?(ACTIVE) && !state.key?(SEALED)
    state[ACTIVE]={"adventure"=>adventure.dup,"attempt"=>attempt.dup,"first_id"=>first.fetch("personal_id"),"wins"=>[]}
    true
  end

  def self.active(state,adventure,attempt)
    return nil unless state["current"]=="UNOVA"
    row=state[ACTIVE]
    return nil unless row.is_a?(Hash) && row["adventure"]==adventure && row["attempt"]==attempt
    wins=row["wins"]
    return nil unless wins.is_a?(Array) && wins.uniq==wins && (wins-MEMBERS).empty?
    row
  end

  def self.abandon(state,adventure,attempt)
    return false unless active(state,adventure,attempt)
    state.delete(ACTIVE)
    true
  end

  def self.record(state,adventure,attempt,actor,result)
    row=active(state,adventure,attempt)
    return false unless row && (MEMBERS.include?(actor) || actor=="ALDER")
    if actor=="ALDER"
      return false unless row["wins"].sort==MEMBERS.sort
    else
      return false if row["wins"].include?(actor)
    end
    return abandon(state,adventure,attempt) if result==:defeat
    return false unless result==:win
    if actor=="ALDER"
      state[SEALED]=row.merge("wins"=>row["wins"].dup,"champion"=>"ALDER")
      state.delete(ACTIVE)
    else
      row["wins"]<<actor
    end
    true
  end

  def self.eligible_other(state,first,adventure,point,native_contains)
    return nil unless first_valid?(state,first,adventure,native_contains) &&
      point==ANCHOR && !state.key?(CLAIM) && !state.key?(ACTIVE)
    seal=state[SEALED]
    return nil unless seal.is_a?(Hash) && seal["adventure"]==adventure &&
      seal["first_id"]==first["personal_id"] && seal["champion"]=="ALDER" &&
      seal["attempt"].is_a?(String) && !seal["attempt"].empty? && seal["wins"].is_a?(Array) &&
      seal["wins"].sort==MEMBERS.sort
    (LEGENDS-[first["species"]]).first
  end

  def self.commit_second(state,first,adventure,point,new_receipt,native_first,native_second)
    other=eligible_other(state,first,adventure,point,native_first)
    return false unless other && native_second==true && new_receipt.is_a?(Hash) &&
      new_receipt["adventure"]==adventure && new_receipt["anchor"]==ANCHOR &&
      new_receipt["species"]==other && new_receipt["personal_id"].is_a?(Integer) &&
      new_receipt["personal_id"]!=first["personal_id"]
    state[CLAIM]=new_receipt.dup
    true
  end
end

if ENV["BLUE_QA_UN10_ORDER"]=="1"
  require "json"
  a=BlueUnovaPostgameReturnContract
  def qa(ok,msg); raise msg unless ok; end
  a::LEGENDS.each do |selected|
    a::MEMBERS.permutation.each do |order|
      anchor=a::ANCHOR
      state={"current"=>"UNOVA","field_events"=>{"UNOVA"=>[a::CREDITS],"KANTO"=>["PRESERVE"]}}
      first={"species"=>selected,"anchor"=>anchor.dup,"adventure"=>"lab-a","personal_id"=>17}
      other=(a::LEGENDS-[selected]).first
      qa(!a.open(state,first,"lab-a","one",false) && !a.open(state,first,"lab-b","one",true),"invalid original receipt accepted")
      qa(a.open(state,first,"lab-a","one",true) && !a.record(state,"lab-a","one","ALDER",:win),"early Alder accepted")
      qa(a.record(state,"lab-a","one",order.first,:win) &&
        a.record(state,"lab-a","one",order.last,:defeat) &&
        !a.record(state,"lab-a","one",order.last,:win),"failed attempt could be revived")
      qa(a.open(state,first,"lab-a","two",true),"fresh attempt refused")
      order.each do |name|
        qa(a.record(state,"lab-a","two",name,:win) && !a.record(state,"lab-a","two",name,:win),"duplicate or missing Elite result")
      end
      qa(a.eligible_other(state,first,"lab-a",anchor,true).nil? && !a.record(state,"lab-a","one","ALDER",:win),
        "four wins or an old attempt enabled the dragon")
      qa(a.record(state,"lab-a","two","ALDER",:win) && a.eligible_other(state,first,"lab-a",anchor,true)==other &&
        a.eligible_other(state,first,"lab-a",[4040,54,11],true).nil? &&
        a.eligible_other(state,first,"lab-b",anchor,true).nil?,"Alder, coordinate or adventure binding wrong")
      wrong=first.dup
      rightful=first.merge("species"=>other,"personal_id"=>99)
      qa(!a.commit_second(state,first,"lab-a",anchor,wrong,true,true) &&
        !a.commit_second(state,first,"lab-a",anchor,rightful,true,false) &&
        a.commit_second(state,first,"lab-a",anchor,rightful,true,true) &&
        !a.commit_second(state,first,"lab-a",anchor,rightful,true,true),"capture identity or repeat guard wrong")
      qa(state.fetch("field_events").fetch("KANTO")==["PRESERVE"],"another region changed")
    end
  end
  puts "UNOVA_UN10_DISTINCT_ALDER_ATTEMPT_AND_SECOND_RETURN_CONTRACT_SOURCE_ONLY "+JSON.generate({
    modeled_scenarios:48,calendar_or_time_used:false,native_tested:false,second_encounter_active:false,
    castle_active:false,published:false})
end
