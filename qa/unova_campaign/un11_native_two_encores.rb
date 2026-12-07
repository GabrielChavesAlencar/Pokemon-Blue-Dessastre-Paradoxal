module BlueUnovaEncoreQA
  Q=BlueMapIDComposedQA
  A=BlueUnovaFirstDragonCaptureQA
  T=BlueUnovaPostgameTrialQA
  R=BlueUnovaPostgameReturnQA
  C=BlueUnovaPostgameReturnContract
  L=BlueUnovaLateLedger
  F=BlueUnovaFinaleBattlesQA
  N=BlueUnovaPostgameNativeProof
  EXIT={"source"=>4045,"event"=>21,"threshold"=>[52,44],"destination"=>4045,"arrival"=>[19,9]}.freeze

  def self.book
    bundle=T.source_context
    return nil unless bundle
    state,first,adventure=bundle
    other=state[C::CLAIM]
    prior=state[C::SEALED]
    return nil unless prior && other && prior["champion"]=="ALDER" &&
      prior["first_id"]==first["personal_id"] && prior["adventure"]==adventure &&
      other["adventure"]==adventure && other["anchor"]==C::ANCHOR &&
      C::LEGENDS.sort==[first["species"],other["species"]].sort && R.owned_once?(first) && R.owned_once?(other)
    L.open(state,adventure,prior.fetch("attempt"),true)
  end

  def self.open
    return T.open unless @mode
    row=book
    return false unless row && Q.position==[4045,19,8]
    @ordinal=(@ordinal || 0)+1
    fresh="#{row.fetch("adventure")}:encore:#{@ordinal}"
    return false unless L.open_encore(row,fresh)
    @ticket=fresh
    true
  end

  def self.leave_hub
    return T.return_to_plaza unless @mode
    row=book
    return false unless row && Q.position==[4022,30,54]
    row["attempt"]=nil
    true
  end

  def self.leave_annex
    row=book
    return false unless @mode && row && Q.position==[4045,52,44]
    row["attempt"]=nil
    true
  end

  def self.annex
    return T.open_annex unless @mode
    row=book
    return false unless row && Q.position==[4022,30,38]
    attempt=row["attempt"]
    attempt && attempt["ticket"]==@ticket && attempt.fetch("wins").sort==L::MEMBERS.sort
  end

  def self.play(actor)
    return T.play(actor) unless @mode
    row=book
    return false unless row && !@busy && Q.position==T::POS[actor] &&
      $game_player.direction==8 && $player.able_pokemon_count>0
    attempt=row["attempt"]
    return false unless attempt && attempt["ticket"]==@ticket
    seen=attempt.fetch("wins")
    legal=actor=="ALDER" ? seen.sort==L::MEMBERS.sort : L::MEMBERS.include?(actor) && !seen.include?(actor)
    return false unless legal
    roster=BlueUnovaPostgameLeagueBW1::ROSTERS.fetch(actor.downcase.to_sym)
    @busy=true
    $blue_dragon_action=:trainer
    begin
      setBattleRule("single","canlose","nomoney")
      result=TrainerBattle.start_core(F.team(actor,roster,T::TYPES.fetch(actor)))
      return false unless book.equal?(row)
      L.encore_result(row,@ticket,actor,result)
    ensure
      @busy=false
    end
  end

  def self.prove(scene,state,profile)
    @mode=true
    row=book
    Q.require!(row && row["closed"].empty? && !row["attempt"],"main Alder reused as encore")
    snapshot=Marshal.dump([state[C::SEALED],state[C::CLAIM]])
    original=[$player.money,$bag.quantity(:MASTERBALL),$bag.quantity(:FULLRESTORE)]
    before=$blue_trial_battles.size
    # The actor fixture replaces its battle party; park exact original dragon objects in the real Box.
    first_id=A.record(state).fetch("receipt").fetch("personal_id")
    second_id=state.fetch(C::CLAIM).fetch("personal_id")
    retained=$player.party.select { |mon| [first_id,second_id].include?(mon.personalID) }.map do |mon|
      [mon,BlueUnovaFirstDragonReceiptQA.hold_in_box(mon)]
    end
    trips=[Q.cross(scene,N::EXIT)]
    orders=[[1,3,0,2],[2,0,1,3]]
    orders.each_with_index do |order,index|
      trips<<Q.cross(scene,N::ENTRY)
      Q.require!(row.fetch("attempt").fetch("wins").empty?,"new bracket reused old victories")
      order.each_with_index do |actor,at|
        expected=L::MEMBERS.fetch(actor)
        File.binwrite($blue_finale_stage,"UN11 encore #{index+1}: #{expected}")
        trips<<Q.cross(scene,N::PATHS.fetch(actor).first)
        N.face(actor,true)
        Q.require!($blue_trial_battles.last[0,2]==[expected,1] &&
          row.fetch("attempt").fetch("wins").include?(expected),
          "native additional win absent for #{expected}: last=#{$blue_trial_battles.last.inspect}; verified captures=#{!book.nil?}")
        if at==0
          count=$blue_trial_battles.size
          N.face(actor,true)
          Q.require!($blue_trial_battles.size==count,"member repeated in the same bracket")
        end
        trips<<Q.cross(scene,N::PATHS.fetch(actor).last)
      end
      trips<<Q.cross(scene,N::ANNEX)
      N.face(4,true)
      Q.require!($blue_trial_battles.last[0,2]==["ALDER",1] && row["closed"].size==index+1 && !row["attempt"],
        "native champion did not close the distinct bracket")
      count=$blue_trial_battles.size
      N.face(4,true)
      Q.require!($blue_trial_battles.size==count,"Alder repeated before the next bracket")
      trips<<Q.cross(scene,EXIT)
    end
    expected=orders.flat_map { |ids| ids.map { |i| [L::MEMBERS.fetch(i),1] }+[["ALDER",1]] }
    Q.require!(trips.size==23 && trips.all? { |edge| edge.fetch("steps")>0 } &&
      $blue_trial_battles.drop(before).map { |a| a[0,2] }==expected &&
      row.fetch("closed").map { |entry| entry.fetch("ticket") }.uniq.size==2 &&
      snapshot==Marshal.dump([state[C::SEALED],state[C::CLAIM]]) &&
      original==[$player.money,$bag.quantity(:MASTERBALL),$bag.quantity(:FULLRESTORE)],
      "rematches altered the already claimed story, payout or native bracket")
    retained.each { |mon,slot| BlueUnovaFirstDragonReceiptQA.restore_to_party(mon,slot) }
    Q.require!(book.equal?(row),"restoring native dragons broke adventure binding")
    dir=File.realpath(File.join(profile,"saves"))
    file=SaveData.get_full_path("File A")
    Q.require!(File.dirname(File.expand_path(file))==dir && File.file?(file) &&
      !File.symlink?(file) && Game.save("File A",safe:true),"unsafe native encore save target")
    File.binwrite(File.join(profile,"encore.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2|10|23|0")
  ensure
    @mode=false
  end

  def self.cold(profile)
    dir=File.realpath(File.join(profile,"saves"))
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,dir.freeze)
    reg=Module.new
    reg.const_set(:REGISTRY,load_data("Data/blue-unova-castle-neutral-registry.dat"))
    Object.const_set(:BlueRegionData,reg)
    load File.expand_path("Data/blue-unova-castle-neutral-regions.rb",Dir.pwd)
    Game.initialize
    Game.set_up_system
    file=SaveData.get_full_path("File A")
    Q.require!(File.dirname(File.expand_path(file))==dir && File.file?(file) && !File.symlink?(file),"unsafe encore cold target")
    data=SaveData.read_from_file(file)
    Q.require!(SaveData.valid?(data),"invalid native encore save")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    row=book
    Q.require!(row && !row["attempt"] && row["closed"].size==2 && row["closed"].all? { |entry|
      entry["champion"]=="ALDER" && entry["members"].sort==L::MEMBERS.sort
    } && Q.position==[4045,19,9],"the two rematches were not preserved on reload")
    File.binwrite(File.join(profile,"encore-reload.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n2|10|23|0")
  end
end

module BlueUnovaEncoreRun
  def run(scene,state,first,captured,profile,transfers)
    super
    BlueUnovaEncoreQA.prove(scene,state,profile)
  end
  def cold(profile); BlueUnovaEncoreQA.cold(profile); end
end
BlueUnovaPostgameReturnProof.singleton_class.prepend(BlueUnovaEncoreRun)
