# White BW1 option contracts only; no trainer, boarding or rewards mounted in the game.
module BlueUnovaFacilitiesContract
  SHIP="ROYAL_UNOVA".freeze
  SUBWAY="BATTLE_SUBWAY".freeze
  DECK=4064
  LINE=4009
  DAYS={
    0=>[7,"RARECANDY"],1=>[4,"LAVACOOKIE"],2=>[3,"BERRYJUICE"],3=>[4,"LAVACOOKIE"],
    4=>[5,"OLDGATEAU"],5=>[4,"LAVACOOKIE"],6=>[6,"RAGECANDYBAR"]
  }.freeze
  EVENING={"SPRING"=>[17*60,20*60],"SUMMER"=>[19*60,21*60],
    "AUTUMN"=>[18*60,20*60],"WINTER"=>[17*60,19*60]}.freeze
  BOARDING_FEE=1000
  DISTANCE_LIMIT=180
  SUBWAY_WINS=7
  SUBWAY_TEAM=3
  KEY="unova_postgame_facility_sessions_qa".freeze

  def self.book(state,adventure,verified)
    return nil unless verified==true && state.is_a?(Hash) && state["current"]=="UNOVA" &&
      adventure.is_a?(String) && !adventure.empty?
    row=state[KEY]
    return row.is_a?(Hash) && row["adventure"]==adventure ? row : nil if state.key?(KEY)
    state[KEY]={"adventure"=>adventure.dup,"ship"=>{},"line"=>[],"active"=>nil,"ids"=>[]}
  end

  def self.royal_preview(season,minute,day)
    span=EVENING[season]
    return nil unless span && minute.is_a?(Integer) && span[0]<=minute && minute<span[1] && DAYS.key?(day)
    count,prize=DAYS.fetch(day)
    {"battles"=>count,"prize"=>prize,"fare"=>BOARDING_FEE}
  end

  def self.board(row,ticket,date,season,minute,day,paid,native_exterior_map,start_time)
    found=royal_preview(season,minute,day)
    return false unless found && paid==BOARDING_FEE && native_exterior_map==4010 && start_time.is_a?(Numeric) &&
      date.is_a?(String) && !date.empty? && !row["ship"].key?(date)
    begin_session(row,ticket,SHIP,found.fetch("battles"),date,start_time,found.fetch("prize"))
  end

  def self.start_subway(row,ticket,team,native_exterior_map)
    return false unless native_exterior_map==4038 && team.is_a?(Array) && team.size==SUBWAY_TEAM &&
      team.all? { |entry| entry.is_a?(Integer) } && team.uniq.size==SUBWAY_TEAM
    begin_session(row,ticket,SUBWAY,SUBWAY_WINS,nil,nil,nil)
  end

  def self.begin_session(row,ticket,kind,count,date,start,prize)
    return false unless !row["active"] && ticket.is_a?(String) && !ticket.empty? && !row["ids"].include?(ticket)
    row["active"]={"kind"=>kind,"ticket"=>ticket.dup,"need"=>count,"date"=>date,
      "started"=>start,"award_intent"=>prize,"wins"=>[]}
    row["ids"]<<ticket.dup
    true
  end

  def self.outcome(row,ticket,map,actor,decision,now)
    session=row["active"]
    return false unless session && session["ticket"]==ticket &&
      actor.is_a?(String) && !actor.empty? && !session["wins"].include?(actor)
    expected=session["kind"]==SHIP ? DECK : LINE
    return false unless expected==map
    if session["kind"]==SHIP
      return false unless now.is_a?(Numeric) && now>=session["started"]
      if now-session["started"]>=DISTANCE_LIMIT
        row["active"]=nil
        return false
      end
    end
    if decision==2
      row["active"]=nil
      return true
    end
    return false unless decision==1
    session["wins"]<<actor.dup
    return true unless session["wins"].size==session["need"]
    if session["kind"]==SHIP
      row["ship"][session["date"]]=session
    else
      row["line"]<<session
    end
    row["active"]=nil
    true
  end
end

if ENV["BLUE_QA_UN11_FACILITIES"]=="1"
  require "json"
  m=BlueUnovaFacilitiesContract
  def ok(v); raise "White facilities contract failed" unless v; end
  state={"current"=>"UNOVA"}
  ok(m.book(state,"one",false).nil?)
  book=m.book(state,"one",true)
  ok(!m.start_subway(book,"nope",[1,1,3],4038) && !m.start_subway(book,"nope",[1,2,3],4040))
  ok(m.start_subway(book,"loss",[1,2,3],4038) && m.outcome(book,"loss",4009,"ONE",2,0) &&
    book.fetch("line").empty? && !m.start_subway(book,"loss",[1,2,3],4038))
  ok(m.start_subway(book,"line",[1,2,3],4038))
  7.times do |i|
    ok(m.outcome(book,"line",4009,"Trainer#{i}",1,0) && !m.outcome(book,"line",4009,"Trainer#{i}",1,0))
  end
  ok(book.fetch("line").size==1 && book.fetch("line").first.fetch("wins").size==7)
  ok(m.royal_preview("SUMMER",18*60,2).nil? && m.royal_preview("SUMMER",19*60,2).fetch("battles")==3)
  ok(!m.board(book,"fare","today","SPRING",17*60,2,0,4010,100))
  ok(m.board(book,"too-late","today","SPRING",17*60,2,1000,4010,100) &&
    !m.outcome(book,"too-late",4064,"FIRST",1,280) && book.fetch("ship").empty?)
  ok(m.board(book,"boat","today","SPRING",17*60,2,1000,4010,100))
  3.times { |i| ok(m.outcome(book,"boat",4064,"Guest#{i}",1,100+i)) }
  ok(book.fetch("ship").fetch("today").fetch("award_intent")=="BERRYJUICE" &&
     !m.board(book,"another","today","SPRING",17*60,2,1000,4010,100))
  puts "UNOVA_UN11_ROYAL_AND_SUBWAY_BW1_FORMAT_SOURCE_ONLY "+JSON.generate({
    weekdays:7,season_windows:4,single_party_size:3,single_wins:7,actual_tickets_charged:0,
    engine_tested:false,activities_active:false,published:false})
end
