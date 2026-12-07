# Model only: no actual reward is minted by this source workflow.
module BlueUnovaLookerSageModel
  CREDITS="N_CASTLE_NATIVE_CREDITS_ENDED".freeze
  OPEN="UNOVA_LOOKER_POSTGAME_BRIEFING".freeze
  COMPLETE="UNOVA_LOOKER_SIX_SAGES_COMPLETE".freeze
  SAGES={
    "GORM"=>[4018,"SWORDSDANCE"],"RYOKU"=>[4046,"CALMMIND"],
    "ZINZOLIN"=>[4015,"HONECLAWS"],"BRONIUS"=>[4014,"ROCKPOLISH"],
    "ROOD"=>[4063,"DOUBLETEAM"],"GIALLO"=>[4059,"BULKUP"]
  }.transform_values(&:freeze).freeze

  def self.flags(state)
    return nil unless state.is_a?(Hash) && state["current"]=="UNOVA"
    field=state.fetch("field_events",nil)
    row=field.is_a?(Hash) && field["UNOVA"]
    return nil unless row.is_a?(Array) && row.include?(CREDITS)
    row
  end

  def self.brief(state,point,reward_written)
    row=flags(state)
    return false unless row && point==4002 && reward_written==true && !row.include?(OPEN)
    row<<OPEN
    true
  end

  def self.sage_mark(name)
    "UNOVA_LOOKER_SAGE_#{name}"
  end

  def self.register_sage(state,name,point,actual_move,reward_written)
    row=flags(state)
    expected=SAGES[name]
    return false unless row && row.include?(OPEN) && expected==[point,actual_move] && reward_written==true
    mark=sage_mark(name)
    return false if row.include?(mark)
    row<<mark
    true
  end

  def self.report(state,point)
    row=flags(state)
    return false unless row && row.include?(OPEN) && point==4002 && !row.include?(COMPLETE) &&
      SAGES.keys.all? { |name| row.include?(sage_mark(name)) }
    row<<COMPLETE
    true
  end
end

if ENV["BLUE_QA_UN11_SAGES"]=="1"
  require "json"
  s=BlueUnovaLookerSageModel
  def gate(ok,msg); raise msg unless ok; end
  count=0
  s::SAGES.keys.permutation.each do |order|
    count+=1
    state={"current"=>"UNOVA","field_events"=>{"UNOVA"=>[],"KANTO"=>["PRESERVE"]}}
    name=order.first
    id,move=s::SAGES.fetch(name)
    gate(!s.brief(state,4002,true) && !s.register_sage(state,name,id,move,true),"pre-credits Sage unlocked")
    state.fetch("field_events").fetch("UNOVA")<<s::CREDITS
    gate(!s.brief(state,4002,false) && !s.brief(state,4040,true) && s.brief(state,4002,true) &&
      !s.brief(state,4002,true),"Looker brief gate wrong")
    gate(!s.report(state,4002) && !s.register_sage(state,"GHETSIS",4040,"TOXIC",true),"early report or Ghetsis accepted")
    order.each do |sage|
      room,tm=s::SAGES.fetch(sage)
      gate(!s.register_sage(state,sage,room+500,tm,true) && !s.register_sage(state,sage,room,tm,false) &&
        s.register_sage(state,sage,room,tm,true) && !s.register_sage(state,sage,room,tm,true),"Sage proof or duplicate wrong")
    end
    gate(!s.report(state,4040) && s.report(state,4002) && !s.report(state,4002),"wrong completion")
    gate(state.fetch("field_events").fetch("KANTO")==["PRESERVE"],"other region was changed")
  end
  puts "UNOVA_UN11_LOOKER_SIX_SAGES_ORDER_FREE_CONTRACT_SOURCE_ONLY "+JSON.generate({
    permutations:count,reward_rehearsal_only:true,native_tested:false,maps_mounted:0,published:false})
end
