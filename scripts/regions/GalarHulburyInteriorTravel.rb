# Galar Hulbury stock transfer bridge. Requires an exact signed detached map
# cohort and the real badge/mission receipts; never opens a synthetic map.
module BlueGalarHulburyInteriorTravel
  PINS={}.freeze
  SCOPE=:hulbury_interiors
  LINKS={
    city_to_lobby:[:city,:lobby],lobby_to_city:[:lobby,:city],
    city_to_table:[:city,:captains_table],table_to_city:[:captains_table,:city],
    lobby_to_mission:[:lobby,:mission],mission_to_lobby:[:mission,:lobby],
    mission_to_arena:[:mission,:arena],arena_to_mission:[:arena,:mission]
  }.transform_values(&:freeze).freeze
  def self.prepare(cohort:,roles:,rows:,map_pins:,isolated:,owner:,verify_map:,permit:,arrived:)
    return nil if @active||!PINS.key?(cohort)||!roles.is_a?(Hash)||roles.keys.sort!=[:arena,:captains_table,:city,:lobby,:mission]||
      roles[:city]!=7004||roles.values.uniq.size!=5||!roles.reject{|k,_|k==:city}.values.all?{|x|x.is_a?(Integer)&&x.between?(7940,7959)}||
      !rows.is_a?(Hash)||rows.keys.sort!=LINKS.keys.sort||!map_pins.is_a?(Hash)||map_pins.keys.sort!=roles.values.sort||
      !map_pins.values.all?{|x|x.is_a?(String)&&x.match?(/\A[a-f0-9]{64}\z/)}||
      ![isolated,owner,verify_map,permit,arrived].all?{|p|p.is_a?(Proc)}
    seats=rows.to_h do |key,row|
      src,dst=LINKS.fetch(key).map{|r|roles.fetch(r)}
      return nil unless row.is_a?(Hash)&&row.keys.sort==[:cap,:event_name,:face,:id,:map,:stand,:target]&&
        row[:map]==src&&row[:id].is_a?(Integer)&&row[:id].between?(7660,7667)&&
        row[:event_name]=="GALAR_HULBURY_PORT_"+key.to_s.upcase&&
        [row[:cap],row[:stand]].all?{|x|x.is_a?(Array)&&x.size==2&&x.all?{|i|i.is_a?(Integer)&&i>=0}}&&
        row[:target].is_a?(Array)&&row[:target].size==4&&row[:target].all?{|i|i.is_a?(Integer)&&i>=0}&&row[:target][0]==dst&&
        [2,4,6,8].include?(row[:target][3])&&
        {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}[row[:face]]==row[:cap].zip(row[:stand]).map{|a,b|a-b}
      [key,row.transform_values{|v|v.is_a?(Array)||v.is_a?(String) ? v.dup.freeze : v}.freeze]
    end.freeze
    return nil unless seats.values.map{|r|[r[:map],r[:id]]}.uniq.size==8
    text=seats.sort.map{|k,r|[k,r[:map],r[:id],*r[:cap],*r[:stand],r[:face],*r[:target],r[:event_name]].join(",")}
    text+=map_pins.sort.map{|mid,h|[mid,h].join(",")}
    return nil unless BlueGalarRailEngineEnvelope.sha256((["galar:hulbury:interior-travel:v1"]+text).join("\n"))==PINS[cohort]
    Gate.new(cohort,seats,map_pins.transform_values{|h|h.dup.freeze}.freeze,isolated,owner,verify_map,permit,arrived)
  end
  def self.publish!(gate)
    return false if @active||!gate.is_a?(Gate)||!gate.bind!
    @active=gate
    true
  end
  def self.authorize!(key,i)
    @active&&@active.arm(key,i)==true
  end
  class Gate
    def initialize(cohort,seats,pins,fence,owner,maps,permit,arrived)
      @cohort,@seats,@pins,@fence,@owner,@maps,@permit,@arrived=cohort,seats,pins,fence,owner,maps,permit,arrived
    end
    def bind!
      return false if @bound||@fence.call!=true||!defined?(BlueGalarNativeActionTransit)||!BlueGalarNativeActionTransit.installed?
      scope_routes=@seats.to_h{|k,r|[k,[r[:map],*r[:target]].freeze]}.freeze
      @bound=BlueGalarNativeActionTransit.configure!(scope:SCOPE,cohort:@cohort,
        verify:method(:verify).to_proc,accepted:method(:accept).to_proc,qualified_routes:scope_routes)==true
    end
    def arm(key,i)
      who=current
      row=@seats[key]
      return false unless @bound&&who&&row&&contact?(key,i,who)
      ticket={key:key,source:$game_map,target:row[:target],identity:who,interpreter:i}.freeze
      previous,@ticket=@ticket,ticket
      return true if BlueGalarNativeActionTransit.arm(SCOPE,ticket)==true
      @ticket=previous
      false
    end
    private
    def current
      o=@owner.call
      return nil unless @fence.call==true&&o.is_a?(Array)&&o.size==4&&o[0]&&o[1]&&
        o[0].equal?($PokemonGlobal)&&o[1].equal?($player)&&o[2]==$player.id&&o[3].is_a?(Integer)
      o.dup.freeze
    end
    def attested?(id)
      $game_map&&$game_map.map_id==id&&@maps.call($game_map,id,@pins.fetch(id))==true
    end
    def contact?(key,i,who)
      row=@seats[key]
      return false unless row&&attested?(row[:map])&&$game_system&&i&&i.equal?($game_system.map_interpreter)&&
        i.running?&&$game_player&&[$game_player.x,$game_player.y,$game_player.direction]==[*row[:stand],row[:face]]
      e=$game_map.events[row[:id]]
      return false unless e&&e.equal?(i.get_self)&&e.id==row[:id]&&e.map_id==row[:map]&&
        e.trigger==0&&[e.x,e.y]==row[:cap]&&e.name==row[:event_name]&&e.list.equal?(i.instance_variable_get(:@list))
      @permit.call(key,i,who)==true
    end
    def verify(phase,t,who)
      return false unless @ticket.equal?(t)&&current==who
      case phase
      when :arm,:depart then $game_map.equal?(t[:source])&&contact?(t[:key],t[:interpreter],who)
      when :arrival then attested?(t[:target][0])
      else false
      end
    end
    def accept(cue)
      t,@ticket=@ticket,nil
      who=current
      return false unless t&&who&&cue[:ticket].equal?(t)&&cue[:scope]==SCOPE&&cue[:cohort]==@cohort&&
        cue[:owner]==who&&cue[:at]==t[:target]&&cue[:native_map].equal?($game_map)&&attested?(t[:target][0])
      @arrived.call(t[:key],cue,who)==true
    end
  end
  private_constant :Gate
end
