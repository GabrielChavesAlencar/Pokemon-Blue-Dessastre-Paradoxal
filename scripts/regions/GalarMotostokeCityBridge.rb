# Compose signed first-visit actor seats and both lift controls.
# Inputs are only generated candidate digests; this source contains no approved pin.
module BlueGalarMotostokeCityBridge
  PINS={}.freeze
  ROLES={center_sonia:[7002,7347,"trainer_BLUE_GALAR_SONIA_QA"].freeze,
    lower_leon:[7002,7348,"NPC_SWSH_Leon"].freeze,
    lobby_registrar:[7101,7349,"trainer_BLUE_GALAR_MOTOSTOKE_REGISTRAR_QA"].freeze}.freeze
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.transform_values(&:freeze).freeze

  def self.prepare(revision:,contacts:,city_sha:,attest:,starter:,reached_city:,endorsement:,isolated:)
    return nil if @started||!revision.is_a?(String)||!PINS.key?(revision)||!hex?(city_sha)||
      !contacts.is_a?(Hash)||contacts.keys.sort!=ROLES.keys.sort||
      ![attest,starter,reached_city,endorsement,isolated].all?{|p|p.is_a?(Proc)}||isolated.call!=true
    bound=contacts.to_h do |key,row|
      id,event,skin=ROLES[key]
      return nil unless row.is_a?(Hash)&&row.keys.sort==[:map,:id,:sprite,:face,:action,:stand,:sha256].sort&&
        row.values_at(:map,:id,:sprite)==[id,event,skin]&&hex?(row[:sha256])&&
        (id!=7002||row[:sha256]==city_sha)&&[row[:action],row[:stand]].all?{|q|
          q.is_a?(Array)&&q.size==2&&q.all?{|n|n.is_a?(Integer)&&n>=0}}&&
        DIR.key?(row[:face])&&row[:stand].zip(DIR[row[:face]]).map{|a,b|a+b}==row[:action]
      [key,row.to_h{|k,v|[k,v.is_a?(Array)||v.is_a?(String) ? v.dup.freeze : v]}.freeze]
    end.freeze
    signed=bound.sort.map{|k,r|[k,r[:map],r[:id],r[:sprite],*r[:action],*r[:stand],r[:face],r[:sha256]].join(",")}
    digest=BlueGalarRailEngineEnvelope.sha256(["galar:motostoke:first-visit:v1",city_sha,*signed].join("\n"))
    return nil unless PINS[revision]==digest&&BlueGalarMotostokeFirstVisit::PINS[revision]==digest&&
      BlueGalarMotostokeLift::PINS[revision]==city_sha
    arm=-> {
      next false if @started||isolated.call!=true
      @started=true
      ready=-> {@published==true&&isolated.call==true}
      validated_starter=->(meta){starter.call(meta) if ready.call}
      story=BlueGalarMotostokeFirstVisit.activate!(revision:revision,
        contact:->(key,i,pin){
          row=bound[key]; m=$game_map; e=i&&i.get_self
          ready.call&&pin==digest&&row&&m&&m.map_id==row[:map]&&
            attest.call(m,row[:map],row[:sha256])==true&&e&&m.events[row[:id]].equal?(e)&&
            [e.id,e.map_id,e.name,e.character_name,e.trigger]==[row[:id],row[:map],"GALAR_MOTOSTOKE_FIRST_"+key.to_s.upcase,row[:sprite],0]&&
            e.list.equal?(i.instance_variable_get(:@list))&&[e.x,e.y]==row[:action]&&$game_player&&
            [$game_player.x,$game_player.y,$game_player.direction]==[*row[:stand],row[:face]]
        },starter:validated_starter,reached_city:reached_city,
        reached_upper:->(meta){BlueGalarMotostokeLift.active&&BlueGalarMotostokeLift.active.upper_arrived?(meta)==true},
        valid_endorsement:endorsement)
      lift=BlueGalarMotostokeLift.configure!(revision:revision,actions:{ascent:7345,descent:7346},
        witness:->(map,pin){ready.call&&pin==city_sha&&attest.call(map,7002,pin)==true},
        legitimate_starter:validated_starter,visit_and_gift:story.method(:lift_entitled?).to_proc)
      next false unless lift&&BlueGalarMotostokeLift.observe! == true
      @published=true
    }
    -> {arm.call==true}
  rescue StandardError
    nil
  end
  def self.hex?(pin);pin.is_a?(String)&&pin.match?(/\A[0-9a-f]{64}\z/);end
  private_class_method :hex?
end
