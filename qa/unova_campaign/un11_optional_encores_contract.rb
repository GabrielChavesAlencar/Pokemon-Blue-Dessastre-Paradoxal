# Logical White BW1 postgame ledger. Native adapters must prove maps, moves and outcomes.
module BlueUnovaLateLedger
  MEMBERS=%w[SHAUNTAL GRIMSLEY CAITLIN MARSHAL].freeze
  OPTIONAL=%w[EASTERN_UNOVA WHITE_FOREST UNDELLA_VISIT ABYSSAL_RUINS BATTLE_SUBWAY ROYAL_UNOVA VOLCARONA].freeze
  LEGENDS={
    "COBALION"=>[4031,%w[SURF],[]],"TERRAKION"=>[4074,[],%w[COBALION]],
    "VIRIZION"=>[4044,[],%w[COBALION]],"KYUREM"=>[4023,[],[]],
    "THUNDURUS"=>[4052,[],[]],"LANDORUS"=>[4007,%w[SURF],%w[THUNDURUS]]
  }.freeze
  KEYS={"EASTERN_UNOVA"=>4056,"WHITE_FOREST"=>4077,"UNDELLA_VISIT"=>4071,
    "ABYSSAL_RUINS"=>4070,"BATTLE_SUBWAY"=>4009,"ROYAL_UNOVA"=>4064,"VOLCARONA"=>4046}.freeze
  LOCKED=%w[VICTINI KELDEO MELOETTA GENESECT TORNADUS].freeze
  LEDGER="unova_white_late_progress_qa".freeze
  CAP=25

  def self.open(state,adventure,alder,verified)
    return nil unless state.is_a?(Hash) && state["current"]=="UNOVA" && verified==true &&
      [adventure,alder].all? { |id| id.is_a?(String) && !id.empty? }
    if state.key?(LEDGER)
      row=state[LEDGER]
      return nil unless row.is_a?(Hash) && row["adventure"]==adventure && row["initial_alder"]==alder
      return row
    end
    state[LEDGER]={"adventure"=>adventure.dup,"initial_alder"=>alder.dup,"visits"=>{},"encounters"=>{},
      "attempt"=>nil,"closed"=>[],"used_tickets"=>[]}
  end

  def self.visit(row,activity,map,verified_moves)
    return false unless OPTIONAL.include?(activity) && KEYS[activity]==map && !row["visits"].key?(activity)
    return false if activity=="ABYSSAL_RUINS" && !verified_moves.include?("DIVE")
    row["visits"][activity]=map
    true
  end

  def self.choose_legend(row,species,map,verified_moves,party_species)
    return nil if LOCKED.include?(species)
    goal=LEGENDS[species]
    return nil unless goal && goal[0]==map && (goal[1]-verified_moves).empty? &&
      (goal[2]-row["encounters"].keys).empty? && !row["encounters"].key?(species)
    return nil if species=="LANDORUS" && (%w[TORNADUS THUNDURUS]-party_species).any?
    species
  end

  def self.record_receipt(row,species,map,verified_moves,party_species,native_receipt)
    return false unless choose_legend(row,species,map,verified_moves,party_species) && native_receipt.is_a?(Hash)
    return false unless native_receipt["adventure"]==row["adventure"] &&
      native_receipt["species"]==species && native_receipt["map"]==map &&
      native_receipt["personal_id"].is_a?(Integer) && native_receipt["outcome"]==4 &&
      row["encounters"].values.none? { |r| r["personal_id"]==native_receipt["personal_id"] }
    row["encounters"][species]=native_receipt.dup
    true
  end

  def self.open_encore(row,ticket)
    return false unless ticket.is_a?(String) && !ticket.empty? && !row["attempt"] &&
      row["closed"].size<CAP && ticket!=row["initial_alder"] && !row["used_tickets"].include?(ticket)
    row["used_tickets"]<<ticket.dup
    row["attempt"]={"ticket"=>ticket.dup,"wins"=>[]}
    true
  end

  def self.encore_result(row,ticket,actor,decision)
    a=row["attempt"]
    return false unless a && a["ticket"]==ticket
    return false unless (actor=="ALDER" ? a["wins"].sort==MEMBERS.sort : MEMBERS.include?(actor) && !a["wins"].include?(actor))
    if decision==2
      row["attempt"]=nil
      return true
    end
    return false unless decision==1
    if actor=="ALDER"
      row["closed"]<<{"ticket"=>ticket.dup,"members"=>a["wins"].dup,"champion"=>"ALDER"}
      row["attempt"]=nil
    else
      a["wins"]<<actor
    end
    true
  end
end

if ENV["BLUE_QA_UN11_LATE"]=="1"
  require "json"
  t=BlueUnovaLateLedger
  def qa(ok); raise "late ledger contract failed" unless ok; end
  total=0
  t::MEMBERS.permutation.each do |order|
    s={"current"=>"UNOVA","field_events"=>{"KANTO"=>["BASELINE"]}}
    qa(t.open(s,"lab","initial-alder",false).nil?)
    row=t.open(s,"lab","initial-alder",true)
    qa(t.open(s,"other","initial-alder",true).nil? && t.open(s,"lab","initial-alder",true).equal?(row))
    qa(!t.visit(row,"ABYSSAL_RUINS",4070,[]) && t.visit(row,"ABYSSAL_RUINS",4070,["DIVE"]) &&
      !t.visit(row,"ABYSSAL_RUINS",4070,["DIVE"]) && !t.visit(row,"WHITE_FOREST",4040,[]))
    qa(t.choose_legend(row,"TERRAKION",4074,[],[]).nil? && t.choose_legend(row,"LANDORUS",4007,["SURF"],["THUNDURUS"]).nil? &&
      t.choose_legend(row,"KYUREM",4040,[],[]).nil?)
    qa(t::LOCKED.all? { |n| t.choose_legend(row,n,4007,["SURF"],[]).nil? })
    qa(t.record_receipt(row,"COBALION",4031,["SURF"],[],{"adventure"=>"lab","species"=>"COBALION","map"=>4031,"personal_id"=>1,"outcome"=>4}) &&
      t.choose_legend(row,"TERRAKION",4074,[],[])=="TERRAKION" && t.choose_legend(row,"VIRIZION",4044,[],[])=="VIRIZION")
    qa(t.record_receipt(row,"THUNDURUS",4052,[],[],{"adventure"=>"lab","species"=>"THUNDURUS","map"=>4052,"personal_id"=>2,"outcome"=>4}) &&
      t.choose_legend(row,"LANDORUS",4007,["SURF"],["THUNDURUS","TORNADUS"])=="LANDORUS")
    qa(!t.open_encore(row,"initial-alder") && t.open_encore(row,"loss") && !t.encore_result(row,"loss","ALDER",1) &&
      t.encore_result(row,"loss",order.first,2) && !t.open_encore(row,"loss") && row["closed"].empty?)
    %w[encore-a encore-b].each do |ticket|
      qa(t.open_encore(row,ticket))
      order.each { |actor| qa(t.encore_result(row,ticket,actor,1) && !t.encore_result(row,ticket,actor,1)) }
      qa(t.encore_result(row,ticket,"ALDER",1) && !t.encore_result(row,ticket,"ALDER",1))
      total+=1
    end
    qa(row["closed"].size==2 && row["initial_alder"]=="initial-alder" && s["field_events"]["KANTO"]==["BASELINE"])
  end
  puts "UNOVA_UN11_OPTIONAL_ENCOUNTERS_AND_DISTINCT_ENCORES_SOURCE_ONLY "+JSON.generate({
    native_tested:false, modeled_complete_rematches:total,extra_rewards:0,maps_mounted:0,
    encounter_active:false,published:false})
end
