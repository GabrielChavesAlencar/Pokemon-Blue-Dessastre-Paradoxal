# Stock Command201 doors from the upper city to registration and the Inn.
# Temporary interior IDs remain detached until exact world stock audit.
module BlueGalarMotostokeEntry
  PINS={}.freeze
  KEY=:@blue_galar_motostoke_first_entries_v1
  ENTRY={
    visit_lobby:[7002,7101,7350,:leave_lobby],
    leave_lobby:[7101,7002,7351,:visit_lobby],
    visit_budew:[7002,7102,7352,:leave_budew],
    leave_budew:[7102,7002,7353,:visit_budew]
  }.transform_values(&:freeze).freeze
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.transform_values(&:freeze).freeze
  OPP={2=>8,4=>6,6=>4,8=>2}.freeze

  def self.prepare(revision:,seats:,verify_map:,starter:,from_south:,lifted:,registered:,isolated:)
    return nil if @active||!PINS.key?(revision)||!seats.is_a?(Hash)||seats.keys.sort!=ENTRY.keys.sort||
      ![verify_map,starter,from_south,lifted,registered,isolated].all?{|x|x.is_a?(Proc)}||isolated.call!=true
    rows=seats.to_h do |key,row|
      at,to,event,back=ENTRY[key]
      return nil unless row.is_a?(Hash)&&row.keys.sort==[:map,:id,:reverse,:action,:stand,:face,:target,:sha256].sort&&
        row.values_at(:map,:id,:reverse)==[at,event,back]&&
        [row[:action],row[:stand]].all?{|v|v.is_a?(Array)&&v.size==2&&v.all?{|x|x.is_a?(Integer)&&x>=0}}&&
        DIR.key?(row[:face])&&row[:stand].zip(DIR[row[:face]]).map{|x,y|x+y}==row[:action]&&
        row[:target].is_a?(Array)&&row[:target].size==4&&row[:target][0]==to&&
        row[:sha256].is_a?(String)&&row[:sha256].match?(/\A[a-f0-9]{64}\z/)
      [key,row.to_h{|k,v|[k,v.is_a?(Array)||v.is_a?(String) ? v.dup.freeze : v]}.freeze]
    end.freeze
    return nil unless rows.all?{|key,r|q=rows.fetch(ENTRY[key].last);r[:target]==[q[:map],*q[:stand],OPP[q[:face]]]}
    sig=rows.sort.map{|key,r|[key,r[:map],r[:id],r[:reverse],*r[:action],*r[:stand],r[:face],*r[:target],r[:sha256]].join(",")}
    return nil unless BlueGalarRailEngineEnvelope.sha256((["galar:motostoke:entries:v1"]+sig).join("\n"))==PINS[revision]
    Gate.new(revision,rows,verify_map,starter,from_south,lifted,registered,isolated)
  rescue StandardError
    nil
  end

  def self.mount!(gate)
    return false if @active||!gate.is_a?(Gate)||gate.bind! != true||
      (!BlueGalarNativeActionTransit.installed?&&BlueGalarNativeActionTransit.install! != true)
    @active=gate
    true
  end
  def self.active;@active;end

  class Gate
    def initialize(rev,rows,map,starter,arrived,lift,registered,isolated)
      @rev,@rows,@map,@starter,@arrived,@lift,@registered,@isolated=rev,rows,map,starter,arrived,lift,registered,isolated
    end
    def bind!
      BlueGalarNativeActionTransit.configure!(scope: :motostoke_entry,cohort:@rev,
        verify:method(:verify).to_proc,accepted:method(:accept).to_proc)
    end
    def lobby_entered?(meta);entered?(meta,:lobby);end
    def hotel_entered?(meta);entered?(meta,:hotel);end

    def authorize!(key,i)
      who=identity
      row=@rows[key]
      return false unless row&&who&&contact(key,i)
      memo=record(who)
      return false unless memo&&allowed?(who,key,memo)
      BlueGalarNativeActionTransit.arm(:motostoke_entry,{key:key,target:row[:target],source:$game_map,
        identity:who,interpreter:i,before:memo}.freeze)
    end

    private
    def identity
      return nil unless @isolated.call==true&&$PokemonGlobal&&$player&&
        defined?(BlueRegions)&&BlueRegions.snapshot&.fetch("current",nil)=="GALAR"
      who=@starter.call($PokemonGlobal)
      return nil unless who.is_a?(Hash)&&who[:owner_id]==$player.id&&who[:personal_id].is_a?(Integer)&&
        @arrived.call($PokemonGlobal)==true
      [$PokemonGlobal,$player,who[:owner_id],who[:personal_id]].freeze
    end
    def record(who)
      empty={owner:who[2],starter:who[3],lobby:false,hotel:false}.freeze
      return empty unless who[0].instance_variable_defined?(KEY)
      row=who[0].instance_variable_get(KEY)
      return nil unless row.is_a?(Hash)&&row.keys.sort==empty.keys.sort&&row.values_at(:owner,:starter)==empty.values_at(:owner,:starter)&&
        [:lobby,:hotel].all?{|k|[true,false].include?(row[k])}&&(!row[:hotel]||row[:lobby])
      row
    end
    def entered?(meta,k)
      who=identity
      who&&who[0].equal?(meta)&&record(who)&.fetch(k)==true
    end
    def allowed?(who,key,memo)
      case key
      when :visit_lobby then @lift.call(who[0])==true
      when :leave_lobby then memo[:lobby]==true
      when :visit_budew then memo[:lobby]&&@lift.call(who[0])==true&&@registered.call(who[0])==true
      when :leave_budew then memo[:hotel]==true
      else false
      end
    end
    def contact(key,i)
      seat=@rows[key];m=$game_map
      e=i&&i.get_self
      m&&e&&m.map_id==seat[:map]&&e.map_id==seat[:map]&&e.id==seat[:id]&&
        @map.call(m,seat[:map],seat[:sha256])==true&&[e.x,e.y]==seat[:action]&&m.events[e.id].equal?(e)&&
        e.name=="GALAR_MOTOSTOKE_ENTRY_"+key.to_s.upcase&&e.trigger==0&&
        e.list.equal?(i.instance_variable_get(:@list))&&$game_player&&
        [$game_player.x,$game_player.y,$game_player.direction]==[*seat[:stand],seat[:face]]
    end
    def verify(step,ticket,who)
      key=ticket[:key]
      return false unless identity==who&&who.equal?(ticket[:identity])&&record(who)==ticket[:before]&&
        allowed?(who,key,ticket[:before])==true
      if step==:arrival
        target=@rows.fetch(ENTRY[key].last)
        return @map.call($game_map,target[:map],target[:sha256])==true
      end
      [:arm,:depart].include?(step)&&contact(key,ticket[:interpreter])==true
    end
    def accept(cue)
      t=cue[:ticket]; who=cue[:owner]
      return false unless cue[:scope]==:motostoke_entry&&cue[:cohort]==@rev&&t&&who&&
        cue[:at]==t[:target]&&cue[:native_map].equal?($game_map)&&verify(:arrival,t,who)==true
      key={visit_lobby: :lobby,visit_budew: :hotel}[t[:key]]
      who[0].instance_variable_set(KEY,t[:before].merge(key=>true).freeze) if key&&!t[:before][key]
      true
    end
  end
  private_constant :Gate
end
