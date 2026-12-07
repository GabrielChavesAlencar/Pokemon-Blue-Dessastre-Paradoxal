# First League climb only. This contract never awards the championship or opens 4040.
module BlueUnovaFirstEliteAttempt
  MEMBERS=%w[SHAUNTAL GRIMSLEY CAITLIN MARSHAL].freeze
  BADGES=%w[TRIO BASIC INSECT BOLT QUAKE JET FREEZE LEGEND].freeze
  FIELD="unova_first_elite_attempt".freeze
  def self.local?(s); s.is_a?(Hash) && s["current"]=="UNOVA"; end
  def self.ready?(s,verified_badges,plaza_arrived)
    local?(s) && plaza_arrived==true && verified_badges.is_a?(Array) && (BADGES-verified_badges).empty?
  end
  def self.open(s,verified_badges,plaza_arrived)
    return false unless ready?(s,verified_badges,plaza_arrived)
    return false if current(s)
    s[FIELD]={"version"=>1,"wins"=>[]}
    true
  end
  def self.current(s)
    return nil unless local?(s)
    v=s[FIELD]
    return nil unless v.is_a?(Hash) && v.keys.sort==%w[version wins] && v["version"]==1
    seen=v["wins"]
    return nil unless seen.is_a?(Array) && seen.uniq==seen && (seen-MEMBERS).empty?
    v
  end
  def self.available?(s,name)
    a=current(s)
    a && MEMBERS.include?(name) && !a["wins"].include?(name)
  end
  def self.record(s,name,outcome)
    return false unless available?(s,name)
    return clear(s) if outcome==:defeat
    return false unless outcome==:win
    current(s)["wins"].push(name)
    true
  end
  def self.clear(s)
    return false unless current(s)
    s.delete(FIELD)
    true
  end
  def self.completed?(s)
    a=current(s)
    !!(a && (MEMBERS-a["wins"]).empty?)
  end
end

if ENV["BLUE_QA_UN08_ATTEMPT"]=="1"
  require "json"
  h=BlueUnovaFirstEliteAttempt
  def require_gate(p,tag); raise tag unless p; end
  orders=h::MEMBERS.permutation.to_a
  orders.each do |order|
    meta={"current"=>"UNOVA","field_events"=>{"UNOVA"=>["OPELUCID_ARRIVED"],"KANTO"=>["PRESERVE"]},
          "achievements"=>{"UNOVA"=>h::BADGES.dup,"JOHTO"=>["BASIC"]}}
    original=Marshal.load(Marshal.dump(meta))
    require_gate(!h.open(meta,h::BADGES.drop(1),true)&&!h.open(meta,h::BADGES,false),"wrong badge or arrival gate")
    require_gate(h.open(meta,h::BADGES,true)&&!h.open(meta,h::BADGES,true),"double open")
    order.each_with_index do |id,i|
      require_gate(h.available?(meta,id)&&h.record(meta,id,:win),"valid win vanished")
      require_gate(!h.record(meta,id,:win) && h.completed?(meta)==(i==3),"double win or premature clear")
    end
    require_gate(h.clear(meta)&&meta==original&&!h.completed?(meta),"clearing leaked state")
    require_gate(h.open(meta,h::BADGES,true),"retry rejected")
    require_gate(h.record(meta,order[1],:win)&&h.record(meta,order[0],:defeat)&&meta==original,"defeat did not reset")
  end
  meta={"current"=>"KANTO"}
  require_gate(!h.open(meta,h::BADGES,true)&&!h.completed?(meta),"other region borrowed an attempt")
  puts "UNOVA_UN08_FIRST_ELITE_ATTEMPT_CONTRACT_SOURCE_ONLY "+JSON.generate({
    permutations:orders.size,release_condition:"four local first-run wins",separate_attempt:true,
    champion_active:false,castle_active:false,native_tested:false,published:false})
end
