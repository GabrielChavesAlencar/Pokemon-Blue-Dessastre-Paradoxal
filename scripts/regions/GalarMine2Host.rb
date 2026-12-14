# Bind verified Mine 2 roles in the authorized isolated host only.
# No wheel/menu shortcuts, map generation, installation, or save-file writes.
module BlueGalarMine2Host
  def self.prepare(packet:,pin:,decode:,enabled:,owner:,initial_species:,water_badge:,post_hop:,
                   attest_live:,attest_trainer:,mine_action:,kabu_scene:)
    ps=[decode,enabled,owner,initial_species,water_badge,post_hop,attest_live,
        attest_trainer,mine_action,kabu_scene]
    return nil unless ps.all?{|p|p.is_a?(Proc)}&&enabled.call==true&&
      packet.is_a?(String)&&packet.bytesize.between?(1,131072)&&hex?(pin)&&
      BlueGalarRailEngineEnvelope.sha256(packet)==pin
    d=decode.call(packet)
    return nil unless d.is_a?(Hash)&&d["scope"]=="galar-mine2-host-v1"&&
      d.values_at("consumer","real_saves","installer")==["isolated",false,false]
    map_pins=d["maps"]
    return nil unless map_pins.is_a?(Hash)&&map_pins.keys.sort==%w[7002 7004 7027 7028 7102]&&
      map_pins.values.all?{|x|hex?(x)}&&d.values_at("scene_revision","travel_revision","travel_cohort").all?{|x|hex?(x)}
    poses=d["actors"]
    return nil unless poses.is_a?(Hash)&&poses.keys.sort==%w[bede francis kabu vincent yell yvonne]
    seats=poses.to_h{|k,v|[k.to_sym,v.transform_keys(&:to_sym)]}
    Binding.new(d,map_pins,seats,enabled,owner,initial_species,water_badge,post_hop,attest_live,attest_trainer,mine_action,kabu_scene)
  rescue KeyError,NoMethodError,ArgumentError
    nil
  end

  def self.hex?(v);v.is_a?(String)&&v.match?(/\A[a-f0-9]{64}\z/);end
  class Binding
    def initialize(d,pins,seats,enabled,owner,initial,water,hop,live,catalog,action,kabu)
      @d,@pins,@seats,@enabled,@owner,@initial,@water,@post_hop=d,pins,seats,enabled,owner,initial,water,hop
      @live,@catalog,@action,@kabu=live,catalog,action,kabu
    end
    def mount!
      return false if @mount_attempted||@enabled.call!=true
      @mount_attempted=true
      @mounting=true
      ready=->{@enabled.call==true && (@ready==true || @mounting==true)}
      live_mine=->(map,id,p){ready.call&&id==7027&&verified?(map,id,p)}
      @story=BlueGalarMine2Story.bind(owner:@owner,roles:BlueGalarMine2Story::FIXED.merge(hotel:7102),
        water_badge:@water,initial_species:@initial,verify:method(:verify_story).to_proc)
      contact=->(m,i,o){@ready==true&&verified?(m,7027,@pins["7027"])&&@action.call(m,i,o)==true}
      ally=BlueGalarMine2HopAlly.bind(owner:@owner,starter_species:@initial,signed_catalog:@catalog)
      @bede=BlueGalarMine2BedeOpponent.bind(contact:contact,owner:@owner)
      @yell=BlueGalarMine2YellOpponent.bind(contact:contact,owner:@owner,initial_species:@initial,hop:ally)
      return false unless @story&&@bede&&@yell&&ally
      scene=BlueGalarMine2SceneBridge.prepare(revision:@d["scene_revision"],pin:@pins["7027"],seats:@seats,
        story:@story,owner:@owner,attest_map:live_mine,drive:method(:drive).to_proc,
        attest_result:method(:attest_scene).to_proc,enabled:ready)
      travel=BlueGalarMine2Travel.prepare(revision:@d["travel_revision"],cohort:@d["travel_cohort"],
        story:@story,owner:@owner,verify:method(:verify_transit).to_proc,
        post_hop:->(o){@ready==true&&@post_hop.call(o)==true})
      return false unless scene&&travel&&BlueGalarMine2Travel.publish!(travel)&&
        (BlueGalarNativeActionTransit.installed?||BlueGalarNativeActionTransit.install!)&&
        BlueGalarMine2SceneBridge.publish!(scene)
      @ready=true
    ensure
      @mounting=false
    end
    def mission_open?;@ready==true&&@enabled.call==true&&@story.kabu_mission_open?;end

    private
    def verified?(m,id,pin)
      !!(@enabled.call==true&&m&&m.equal?($game_map)&&m.map_id==id&&pin==@pins[id.to_s]&&@live.call(m,id,pin)==true)
    end
    def verify_transit(phase,t,o,row,cohort,pin)
      return false unless @ready==true&&cohort==@d["travel_cohort"]&&o==@owner.call&&
        [:arm,:depart,:arrival].include?(phase)&&t[:target]==row[4]
      expected=phase==:arrival ? row[4][0] : row[0]
      (phase==:arrival||t[:source].equal?($game_map))&&verified?($game_map,expected,pin)
    end
    def drive(r)
      return nil unless @ready==true&&@enabled.call==true
      @approved=@issued=nil
      case r[:scene]
      when :bede
        @bede.run(r) if signed_records?([BlueGalarMine2BedeOpponent::RECORD])
      when :yell
        @yell.run(r) if signed_records?(BlueGalarMine2YellOpponent::FOES)
      when :kabu
        source=$game_map
        started=@owner.call
        return nil unless @kabu.call(r[:interpreter],started)==true&&source.equal?($game_map)&&
          started==@owner.call&&verified?(source,7027,@pins["7027"])
        # The local dialogue must commit while the signed event remains
        # active. The physical exit performs a separate stock transfer.
        @issued={request:r,map:7027,owner:r[:owner],starter:r[:starter],kind: :completed_scene,
          speaker: :kabu,contact: :mine2_south_training,completed:true}.freeze
      else nil
      end
    end
    def signed_records?(ids)
      ids.all? do |id|
        row=GameData::Trainer.try_get(*id)
        row&&@catalog.call(id,row)==true
      end
    end
    def attest_scene(r,receipt,who)
      return false unless @ready==true&&@enabled.call==true&&who==@owner.call
      good=case r[:scene]
      when :bede then @bede.attest(r,receipt,who)
      when :yell then @yell.attest(r,receipt,who)
      when :kabu then receipt.equal?(@issued)
      else false
      end
      @issued=nil
      @approved=good ? receipt : nil
      good
    end
    def verify_story(k,r,own,roles)
      return false unless @ready==true&&@enabled.call==true&&own==@owner.call&&
        verified?($game_map,r[:map],@pins[r[:map].to_s])
      if [:bede,:yell,:kabu].include?(k)
        return false unless r.equal?(@approved)
        @approved=nil
        return true
      end
      if [:entered,:outskirts,:motostoke].include?(k)
        cue=r[:native_cue]
        return cue.is_a?(Hash)&&cue.frozen?&&cue[:scope]==:mine2_outskirts&&cue[:cohort]==@d["travel_cohort"]&&
          cue[:owner]==own&&cue[:source].map_id==r[:from]&&cue[:role]==r[:map]&&cue[:native_map].equal?($game_map)
      end
      row=BlueGalarMine2Travel::ROUTES[k]
      ticket=r[:native_ticket]
      !!(row&&ticket.is_a?(Hash)&&ticket.frozen?&&ticket[:key]==k&&ticket[:identity]==own&&
        ticket[:source].equal?($game_map)&&ticket[:target]==row[4]&&r[:to]==row[4][0])
    end
  end
  private_constant :Binding
end
