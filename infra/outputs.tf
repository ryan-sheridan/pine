output "ip" {
  value = aws_eip.pine.public_ip
}

output "url" {
  value = "http://${aws_eip.pine.public_ip}/"
}

output "instance_id" {
  value = aws_instance.pine.id
}

output "ssh" {
  value = "ssh -i ~/.ssh/stage_deploy ubuntu@${aws_eip.pine.public_ip}"
}

output "stage_ip" {
  value = aws_eip.pine_stage.public_ip
}

output "stage_url" {
  value = "http://${aws_eip.pine_stage.public_ip}/"
}

output "stage_instance_id" {
  value = aws_instance.pine_stage.id
}

output "stage_ssh" {
  value = "ssh -i ~/.ssh/stage_deploy ubuntu@${aws_eip.pine_stage.public_ip}"
}
