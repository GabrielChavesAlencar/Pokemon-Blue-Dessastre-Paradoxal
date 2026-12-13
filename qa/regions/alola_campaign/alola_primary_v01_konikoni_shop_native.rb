# frozen_string_literal: true
require_relative "alola_primary_v01_diglett_route9_native"
require_relative "alola_primary_v01_konikoni_shop"

module AlolaPrimaryV01KonikoniShopProbe
  T=BlueAlolaV01KonikoniShop
  P=AlolaPrimaryV01DiglettRoute9Probe
  A=P::A
  J=P::J
  H=P::H
  N=P::N
  MARK="ALOLA_PRIMARY_V01_PROBOPASS_OLIVIA_LETTER_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_PROBOPASS_OLIVIA_LETTER_REOPEN_OK"
  module Dialogue
    def say(text); J.show_for_qa { super(text) }; end
  end
  def self.walk(tag)
    mid=tag.start_with?("r9-") ? 6018 : (tag.start_with?("konikoni-") ? 6005 : 6100)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-konikoni-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[mid,x,y])
    end
  end
  def self.port(key)
    m,_,i,_,s,d,_,a=T::PORTS.fetch(key)
    J::Y.action(i,d,[m,*s],a[1,3],a[4],timeout:90)
  end
  def self.note
    at=[6100,11,7]
    J::Y.action(2,8,at,at,8,timeout:130)
    T.outcome
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01LushTotem.prepare_catalog!,
      "Konikoni needs previous regional catalog")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Konikoni save outside QA")
    old=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Konikoni needs legitimate Looker save")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(J::DialogueInput)
    T.singleton_class.prepend(Dialogue)
    bag=T::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="konikoni_shop_v01"
      A.need(A.position==[6018,34,3] && T.state==0,"expected first trip to Konikoni after Looker")
      H.scene(box) do
        walk("r9-city")
        port(:into_city)
        walk("konikoni-shop")
        port(:into_shop)
        walk("shop-probopass")
        A.need(note==:given && T.letter_seen? && note==:already_given,"Probopass did not give letter and Max Potion once")
      end
      A.need(T::INV.inventory==bag.merge(T::REWARD=>bag.fetch(T::REWARD,0)+1),
        "Olivia's letter modified the wrong items")
      marker=MARK
    elsif phase=="konikoni_shop_v01_cold"
      A.need(A.position==[6100,11,7] && T.letter_seen?,"Olivia letter lost after reopening")
      H.scene(box) do
        A.need(note==:already_given,"Probopass duplicated the reward")
        walk("shop-return")
        port(:out_shop)
        walk("konikoni-return")
        port(:into_nine)
        port(:into_city)
        walk("konikoni-shop")
        port(:into_shop)
        walk("shop-probopass")
      end
      A.need(T::INV.inventory==bag,"return to jewellery repeated the reward")
      marker=COLD
    else
      raise "unknown Konikoni phase"
    end
    A.need(A.position==[6100,11,7] && T.letter_seen? && T.state==2 &&
      File.binread(slot)==old && Dir.empty?(box) && !File.exist?("Data/Map6051.rxdata"),
      "Konikoni wrote outside QA or opened an unmounted Memorial Hill")
    A.need(Game.save("File A",safe:true),"could not save Konikoni note") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6100,3].join(","))
    puts marker
  end
end
