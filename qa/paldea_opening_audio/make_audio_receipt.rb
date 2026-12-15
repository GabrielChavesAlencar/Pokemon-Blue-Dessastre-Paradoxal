# frozen_string_literal: true
# Deployer-side receipt formatter only; no game or save writes.
# Usage: ruby make_audio_receipt.rb before.tsv after.tsv expected.sha actual.sha > AudioReceipt.tsv
# SHA manifests use exact rows: NNN<TAB>64 lowercase hex, sorted numerically.
require_relative "PaldeaAudio"
module PaldeaAudioReceiptBuilder
  A=BluePocoPaldeaAudio
  def self.bytes(path)
    raise ArgumentError,"not a regular input" unless File.lstat(path).file?
    raw=File.binread(path,A::RECEIPT_LIMIT+1)
    raise ArgumentError,"invalid packet" unless raw.bytesize<=A::RECEIPT_LIMIT && raw.end_with?("\n")
    raw
  end
  def self.sha_rows(path)
    rows=bytes(path).split("\n",-1)
    rows.pop
    wanted=A::TRACKS
    raise ArgumentError,"wrong SHA index" unless rows.map{|line| line.split("\t",-1)[0]}==wanted.map{|n| format("%03d",n)}
    rows.to_h do |row|
      code,sha,*rest=row.split("\t",-1)
      raise ArgumentError,"invalid SHA row" unless rest.empty? && sha && A::SHA256.match?(sha)
      [code,sha]
    end
  end
  def self.compose(before,after,expected,actual)
    raw=bytes(before)
    raise ArgumentError,"audio observation changed during verification" unless raw==bytes(after)
    source=sha_rows(expected)
    raise ArgumentError,"installed whole-file SHA mismatch" unless source==sha_rows(actual)
    lines=raw.split("\n",-1)
    lines.pop
    magic,root,*extra=lines.shift.to_s.split("\t",-1)
    raise ArgumentError,"wrong install root" unless magic==A::OBSERVATION_MAGIC && extra.empty? &&
      root && root.start_with?("/") && root!="/" && !/[\x00-\x1f\x7f]/.match?(root)
    raise ArgumentError,"wrong observation index" unless lines.map{|line| line.split("\t",-1)[0]}==source.keys
    body=lines.map do |line|
      code,size,mtime,ctime,sample,*rest=line.split("\t",-1)
      raise ArgumentError,"invalid observation row" unless rest.empty? &&
        size && /\A[1-9][0-9]{0,8}\z/.match?(size) && size.to_i.between?(5,A::MAX_ASSET_BYTES) &&
        [mtime,ctime].all?{|stamp| stamp && /\A-?[0-9]{1,19}\.[0-9]{9}\z/.match?(stamp)} &&
        sample && A::SHA256.match?(sample)
      [code,source.fetch(code),size,mtime,ctime,sample].join("\t")
    end
    ([[A::RECEIPT_MAGIC,root].join("\t")]+body).join("\n")+"\n"
  end
end
if $PROGRAM_NAME==__FILE__
  abort "usage: ruby make_audio_receipt.rb before.tsv after.tsv expected.sha actual.sha" unless ARGV.length==4
  begin
    body=PaldeaAudioReceiptBuilder.compose(*ARGV)
    STDOUT.binmode
    STDOUT.write(body)
  rescue ArgumentError,SystemCallError
    abort "Paldea media receipt refused; inputs invalid or failed verification"
  end
end
